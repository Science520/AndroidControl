"""Owner-approved relaxed screen inventory. Never consult probe outputs or model scores."""
from common4 import *
from inventory import Near,bits4,pic,ThreadPoolExecutor
from collections import Counter,defaultdict
import re,numpy as np,unicodedata
from PIL import Image
p=RR.parent/'v2'
def target(r):
    a=r['action'];k=a['action_type']
    if k in ('click','long_press'):
        im=r['screenshot']
        return dict(action=k,x=round(a['x']/im['width'],4),y=round(a['y']/im['height'],4))
    if k=='input_text':return dict(action='type',text=a['text'])
    if k=='scroll':return dict(action=k,direction=a['direction'])
    if k=='open_app':return dict(action=k,app_name=a['app_name'])
    return dict(action=dict(navigate_back='back',navigate_home='home',wait='wait')[k])
def norm(s):return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
def apps(seq):
    return sorted(set(norm(r['action']['app_name']) for r in seq if r['action']['action_type']=='open_app' and r['action']['app_name'].strip()))
def template(goal):
    z=re.sub(r'"[^"]*"|“[^”]*”|https?://\S+|[\w.+-]+@[\w.-]+|\d+(?:[.:/-]\d+)*',' SLOT ',norm(goal))
    return ' '.join(re.findall(r'[\w]+',z))
def select():
    src=p/'splits/train.jsonl'
    by=defaultdict(list)
    for r in rows(src):
        assert r['split']=='train'
        by[r['episode_id']].append(r)
    assert len(by)==13389
    for v in by.values():v.sort(key=lambda t:t['step_id'])
    train=list(rows(A/'data/train_subset.jsonl'))
    ts={r['episode_id'] for r in train}
    blocked=set()
    counts={'train_episodes':len(by)}
    def drop(label,ids):
        before=len(blocked);blocked.update(set(ids)&set(by));counts[label]=len(blocked)-before
        log(label,counts[label],len(by)-len(blocked))
    drop('adapter_episodes',ts)
    drop('validation_probe',(x['episode_id'] for name in ('eval_probe_labelled','eval_validation') for x in rows(A/f'data/{name}.jsonl')))
    drop('review',(x['data'][k].split(':')[1] for f in ('R/tasks.json','R2/tasks_v2.json') for x in read(p/f) for k in ('partner_source_id','source_id') if k in x['data']))
    drop('annotation',(x['episode'] for x in read(RR/'stage5/annotation/pilot.json')))
    drop('earlier_models',(x['episode_id'] for x in rows(RR/'stage4/data/originals.jsonl') if x['dataset_id']=='android_control'))
    drop('earlier_pilot',(x['episode'] for x in read(RR/'reassessment_20261215/eligible.json')))
    imgs={x['screenshot_sha256'] for name in ('stage_a','stage_a_v2') for x in rows(RR/f'stage5/{name}/cases.jsonl')}
    drop('stage_a_images',(e for e,seq in by.items() if any(x['screenshot']['sha256'] in imgs for x in seq)))
    drop('previous_cohort',(x.split(':')[1] for x in read(RR/'history_resume_20261215/private/cohort.json')['screens']))
    drop('history_inventory',(a.split(':')[1] for a,b in read(V/'private/ordered.json')))
    allcases=[u for d in ['history_transfer_20261216','history_format_v2','history_acl_v3','history_acl_v4','history_acl_v6'] for f in (RR/d/'private').glob('*.cases') for u in read(f)]
    used={x['source_id'] for x in allcases}
    drop('other_evaluations',(e for e,seq in by.items() if any(x['source_id'] in used for x in seq)))
    assert ts<=blocked
    exact={r['screenshot']['sha256'] for e in blocked for r in by[e]}
    exact.update(x['screenshot_sha256'] for x in train)
    exact.update(u['sha'] for u in allcases if 'sha'in u)
    near=Near()
    for u in rows(RR/'stage4/audit/image_cache.jsonl'):
        near.add(bits4(u['dhash']));exact.add(u['sha256'])
    # Project's precomputed pixel-only lookup, restricted to admitted train images.
    allow={r['screenshot']['sha256']for seq in by.values() for r in seq}
    with np.load(p/'splits/dhash.npz',allow_pickle=False) as d:
        table={h:bits4(b) for h,b in zip(d['sha'],d['bits']) if h in allow}
    assert set(table)==allow
    for h in exact&allow:near.add(table[h])
    foreign={u['sha']:u['path'] for u in allcases if 'sha' in u and u['sha'] not in allow}
    log('other panel image count',len(foreign))
    def more(z):
        h,path=z
        a,_,b=pic(dict(screenshot=path));assert a==h
        return b
    with ThreadPoolExecutor(6) as pool:
        for b in pool.map(more,foreign.items()):near.add(b)
    orig=W.parent/'history_acl_v8'
    qids=(orig/'Q_episodes.sha256').read_text().splitlines()
    assert len(qids)==285 and len(set(by)-blocked)==3708
    eligible=[];ct=Counter()
    visited=0
    for e in sorted(set(by)-blocked,key=lambda z:sha('ac8-episode-v1|'+z)):
        if visited==475:
            assert [sha('ac8-episode-v1|'+u) for u,_,_ in eligible]==qids
            assert [x['source_id'] for _,x,_ in eligible]==[c['source_id'] for c in read(orig/'private/Q.cases')]
            eligible=[];ct=Counter()
        visited+=1
        seq=by[e]
        if [x['step_id'] for x in seq]!=list(range(len(seq))):ct['noncontiguous']+=1;continue
        choices=[]
        for i,x in enumerate(seq[1:],1):
            hist=[target(t) for t in seq[max(0,i-3):i]]
            if not any(len(z)>1 for z in hist):continue
            if not x['instruction'] or not all(T.valid(z) for z in hist+[target(x)]):continue
            choices.append((sha('ac8-step-v1|'+x['source_id']),i,hist))
        if not choices:ct['no_eligible_step']+=1;continue
        _,i,hist=min(choices);x=seq[i]
        h=x['screenshot']['sha256']
        if h in exact:ct['exact']+=1;continue
        if near.hit(table[h]):ct['perceptual']+=1;continue
        with Image.open(ROOT/x['screenshot']['path']) as im:
            if im.size!=(x['screenshot']['width'],x['screenshot']['height']):ct['geometry']+=1;continue
        exact.add(h);near.add(table[h]);eligible.append((e,x,hist))
        if len(eligible)==400:break
    counts.update(ct)
    log('filters',counts,len(eligible))
    assert len(eligible)==400
    cases=[];gold={};group=[];ids=[]
    known={a for e in ts for a in apps(by[e])}
    templates={template(x['goal']) for x in train}
    for e,x,hist in eligible:
        a=apps(by[e]);g=template(x['instruction'])
        group.append([a or ['unknown'],g,bool(a and set(a).isdisjoint(known))])
        ids.append(sha('ac8-episode-v1|'+e))
        cases.append(dict(source_id=x['source_id'],goal=x['instruction'],history=hist,path=x['screenshot']['path'],sha=x['screenshot']['sha256']))
        gold[x['source_id']]=target(x)
    assert len(set(ids))==len(gold)==400 and not set(ids).intersection(qids)
    pcount=sum(any(y['action'] in ('click','long_press') for y in c['history']) for c in cases)
    aset={app for x in group for app in x[0]}-{'unknown'}
    raw_goals={x['goal'] for x in train}
    stats=dict(first=476,last=visited,exact_goal_screens=sum(x['goal'] in raw_goals for x in cases),filters=counts,panel=len(cases),length=dict(Counter(len(v['history']) for v in cases)),P=pcount,
             actions=dict(Counter(x['action'] for x in gold.values())),app_names=len(aset),overlap_apps=len(aset&known),
             unseen_screens=sum(v[2] for v in group),unknown_screens=sum(v[0]==['unknown'] for v in group),
             normalized_goals=len({v[1] for v in group}),overlap_goal_screens=sum(v[1] in templates for v in group),
             source=digest(src),allowed_images=len(allow),other_images=len(foreign))
    for k,a in [('Q2.cases',cases),('Q2.groups',group),('Q2.gold',gold)]:put(Q/k,a,True)
    put(W/'Q2_inventory.json',stats,True)
    put(W/'Q2_episodes.sha256','\n'.join(ids)+'\n',True)
    log('sealed',stats)
if __name__=='__main__':select()
