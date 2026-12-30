"""Read prior events from the frozen train inventory and aligned AX cache only."""
from core import *
import re,gzip,unicodedata as uni
from collections import Counter,defaultdict
from PIL import Image
AX=B.parent/'stage5/accessibility_tree'
sys.path.insert(0,str(AX))
from android_env.proto.a11y.android_accessibility_forest_pb2 import AndroidAccessibilityForest as Forest
def target(r):
    a=r['action'];k=a['action_type']
    if k in ('click','long_press'):
        im=r['screenshot']
        return dict(action=k,x=round(a['x']/im['width'],4),y=round(a['y']/im['height'],4))
    if k=='input_text':return dict(action='type',text=a['text'])
    if k=='scroll':return dict(action=k,direction=a['direction'])
    if k=='open_app':return dict(action=k,app_name=a['app_name'])
    return dict(action=dict(navigate_back='back',navigate_home='home',wait='wait')[k])
def contains(b,x,y):return b.left<=x<b.right and b.top<=y<b.bottom
def norm(t):return ' '.join(uni.normalize('NFKC',t).casefold().split())
def identify(f,k,x,y):
    wins=[w for w in f.windows if w.display_id==0 and contains(w.bounds_in_screen,x,y)]
    if len(wins)!=1:return 'window_count',None
    nodes=[n for n in wins[0].tree.nodes if n.is_visible_to_user]
    hits=[n for n in nodes if contains(n.bounds_in_screen,x,y) and
          (n.is_clickable if k=='click' else n.is_long_clickable)]
    if not hits:return 'no_actionable_node',None
    if len(hits)!=1:return 'multiple_actionable_nodes',None
    n=hits[0]
    if n.is_password or not n.is_enabled:return 'protected_or_disabled',None
    names=[x.strip() for x in (n.text,n.content_description) if x.strip()]
    if not names:return 'missing_own_label',None
    if len(set(map(norm,names)))!=1:return 'conflicting_labels',None
    t=names[0]
    if re.fullmatch(r"[\w-]+(?:\.[\w-]+)+",t) or t.count(chr(34))%2:return "unsafe_or_unclear",None
    if (not any(c.isalpha() for c in t) or any(uni.category(c)[0]=='C' for c in t)
        or re.search(r'[\[\]{}<>]|:id/|https?://|@|…|\.\.\.',t) or len(t)>80):return 'unsafe_or_unclear',None
    if sum(any(norm(v)==norm(t) for v in (u.text,u.content_description)) for w in f.windows
           if w.display_id==0 for u in w.tree.nodes if u.is_visible_to_user)!=1:return 'duplicate_label',None
    return 'verified',t

def main():
    src=B.parent.parent/'v2/splits/train.jsonl'
    h=digest(src)
    assert h==read(V/'Q2_inventory.json')['source']
    cs=read(Q/'Q2.cases');ids=(V/'Q2_episodes.sha256').read_text().splitlines()
    want={};taps={};freq=Counter()
    for i,c in enumerate(cs):
        prefix,e,j=c['source_id'].split(':');j=int(j)
        assert prefix=='ac' and ids[i]==sha('ac8-episode-v1|'+e) and len(c['history'])==min(j,3)
        for l,a in enumerate(c['history']):
            step=j-len(c['history'])+l
            want[f'ac:{e}:{step}']=(i,l,a)
            freq[a['action']]+=1
    pat=re.compile(rb'"source_id":\s*"([^"]+)"')
    for line in src.open('rb'):
        sid=pat.search(line)[1].decode()
        if sid not in want:continue
        i,l,a=want.pop(sid);r=json.loads(line)
        e,j=r['episode_id'],r['step_id']
        assert r['split']=='train' and f'ac:{e}:{j}'==sid==r['source_id'] and target(r)==a
        if a['action'] not in ('click','long_press'):continue
        assert set(r['action'])=={'action_type','x','y'}
        assert set(r['provenance'])=={'annotation_channel','source_shard','human_approved','instruction_scope'}
        assert set(r)==set('dataset_id source_id episode_id step_id screenshot next_screenshot instruction step_instruction action accessibility_tree app_id split source_hash license provenance'.split())
        im=r['screenshot'];x,y=r['action']['x'],r['action']['y']
        assert 0<=x<im['width'] and 0<=y<im['height']
        assert digest(A/im['path'])==im['sha256']
        with Image.open(A/im['path']) as img:
            assert img.size==(im['width'],im['height']) and img.getexif().get(274,1)==1
            img.load()
        taps[e,j]=dict(i=i,l=l,x=x,y=y,op=a['action'],screen=im['sha256'],step=j)
    assert not want and len(taps)==470
    log('all prior commands and pre-tap images matched',freq)
    audit=defaultdict(list);idxhash={}
    for p in sorted(AX.glob('*00020.jsonl')):
        idxhash[p.name]=digest(p)
        with gzip.open(p.with_suffix('.trees.pb.gz'),'rb') as fh:
            for line in p.open():
                r=json.loads(line);key=(r['episode'],r['step'])
                if key not in taps:continue
                d=taps.pop(key);assert r['screenshot']==d['screen']
                fh.seek(r['offset']);b=fh.read(r['length']);assert hashlib.sha256(b).hexdigest()==r['tree']
                f=Forest.FromString(b)
                reason,label=identify(f,d['op'],d['x'],d['y'])
                audit[d['i']].append(dict(d,tree=r['tree'],reason=reason,label=label))
    assert not taps
    counts=Counter();screens=Counter();eligible=[];cases=[]
    for i in range(400):
        rows=sorted(audit[i],key=lambda d:d['l'])
        counts.update(d['reason'] for d in rows)
        reasons=[d['reason'] for d in rows if not d['label']]
        reason='no_tap' if not rows else reasons[0] if reasons else 'eligible'
        screens[reason]+=1
        if reason=='eligible':eligible.append(i)
        cases.append(dict(i=i,id=ids[i],taps=len(rows),reason=reason,all_failures=reasons))
    assert eligible and len(set(ids))==400
    put(D/'ax.json',audit)
    put(O/'cases.json',cases)
    put(O/'coverage.json',dict(n=400,eligible=eligible,histories=freq,by_first_failure=screens,taps=counts,
        outcomes=0,eligible_taps=sum(len(audit[i]) for i in eligible),ax_digest=digest(D/'ax.json'),
        train=h,ax_indices=idxhash,recovery=digest(AX/'recover.py'),schema=digest(D/'schema.md'),mobile=digest(D/'mobile.py')))
    log('name-eligible',len(eligible),counts,screens)
if __name__=='__main__':main()
