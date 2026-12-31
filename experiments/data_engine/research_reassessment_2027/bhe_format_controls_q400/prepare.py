"""Build sealed histories. No target or post-decision observation is used."""
from study import *
from templates import *
import collections,math,secrets
from render9 import T,eval9,render
from transformers import AutoTokenizer
from concurrent.futures import ThreadPoolExecutor
def main(old,source):
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    pins=read(old/'source_hashes.json')
    assert digest(old/'source_hashes.json')==read(source/'audit.json')['private_hash_index']
    def check(k):
        assert digest(A/k)==pins[k],k
    with ThreadPoolExecutor(6) as pool:list(pool.map(check,pins))
    log('source hashes',len(pins))
    put(D/'source_hashes.json',pins)
    assert read(source/'matching.json')['inputs']==digest(old/'inputs.json')
    assert read(source/'coverage.json')['ax_digest']==digest(old/'ax.json')
    ax=read(old/'ax.json');prev=read(old/'inputs.json')
    assert digest(old/'scores.jsonl')==read(source/'scoring.json')['score']=='903a6dbdb24786c9a28d6bc1300433e22177a326069c0d2ec0234637fe0d1b76'
    put(D/'adapters.json',read(source/'adapters.json'))
    assert len({r['weight'] for r in read(D/'adapters.json')})==16
    cs=read(Q/'Q2.cases');idx=read(Q/'Q2.index')
    ep=(V/'Q2_episodes.sha256').read_text().splitlines()
    assert len(set(ep))==len(cs)==len(idx)==400
    eligible=read(source/'freeze.json')['eligible']
    sigs={(i,h):s for i,h,s in read(old/'transfer.signatures')}
    data={(x['i'],x['cell']):x for x in read(Q/'b.eval') if x['folder']=='Q2'}
    assert len(data)==4400
    inputs={};meta={};groups=[[],[],[]]
    def vis(ids):return [(j,t) for j,t in enumerate(ids) if t in (151652,151653,151655)]
    for i,c in enumerate(cs):
        z=idx[i];hist=c['history']; _,e,j=c['source_id'].split(':')
        assert ep[i]==sha('ac8-episode-v1|'+e) and z['sha']==c['sha'] and z['source']==sha(c['source_id'])
        assert len(hist)==min(3,int(j)) and digest(Q/'Q2'/f'{i}.npy')==z['pixels']
        labels={x['l']:x['label'] for x in ax[str(i)]}
        assert labels.keys()=={k for k,v in enumerate(hist) if v['action'] in TAPS}
        assert all(x['step']==int(j)-len(hist)+x['l'] and x['op']==hist[x['l']]['action'] for x in ax[str(i)])
        ok=i in eligible
        assert ok==bool(labels and all(labels.values()))==(str(i) in prev)
        g=0 if ok else 1 if labels else 2
        groups[g].append(i)
        base=z['frame'].replace('V4_PLACEHOLDER',render(c,'Haab'))
        head,rest=base.rsplit('\nPrevious actions:\n',1)
        actual,tail=rest.rsplit('\nChoose the next action.',1)
        assert head.endswith('Goal: '+c['goal']) and 'In your answer, replace KEY with "action".' in tail
        assert actual==history(hist,'R',labels) and all(T.dumps(v)==compact(v) for v in hist)
        inputs[i]={}
        for h in MODES[:[7,6,4][g]]:
            body=history(hist,h,labels)
            txt=head+'\nPrevious actions:\n'+body+'\nChoose the next action.'+tail
            if h=='OUT':
                assert body.count(LINE)==len(hist) and body.replace(LINE,'')==actual
                assert body.replace('}'+LINE,',"status":"ok"}')==history(hist,'IN',labels)
            if h in ['TJ','TP']:
                for k,v in enumerate(hist):
                    a=event(v,h)
                    if k in labels:assert (json.loads(a) if h=='TJ' else dict(action=a))==dict(action=v['action'])
                    else:assert a==compact(v)
            ids=tok.encode(txt,add_special_tokens=False)
            assert tok.decode(ids,clean_up_tokenization_spaces=False)==txt and len(ids)+96<=2048
            assert vis(ids)==vis(data[i,'Q4']['ids']) and ids.count(151655)==math.prod(z['grid'])//4
            x=dict(i=i,cell=h,ids=ids,text=sha(txt),**{k:z[k] for k in ['grid','pixels','sha']})
            if h in ('Q4','IN'):
                k='Q7' if h=='IN' else h
                assert eval9(c,k,z['frame'])==txt and dict(x,cell=k,folder='Q2')==data[i,k]
            if h in ('R','N'):
                assert sigs[i,h]==sha(dump(x))
                if ok:assert prev[str(i)][h]==x
            inputs[i][h]=x
        meta[i]=dict(group=['named','other','none'][g],taps=len(labels),events=len(hist),
            lengths={h:len(x['ids']) for h,x in inputs[i].items()},
            old={f'Q{k}':len(data[i,f'Q{k}']['ids']) for k in range(1,10)})
    assert list(map(len,groups))==[41,262,97]
    for sub,counts in [(range(400),[97,175,89,39]),(eligible,[0,38,3,0])]:
        assert [sum(meta[i]['taps']==t for i in sub) for t in range(4)]==counts
    assert sum(meta[i]['taps'] for i in eligible)==44
    schedule=[]
    for group in groups:
        group.sort(key=lambda i:sha('p1-order-v1|'+ep[i]))
        for k in range(0,len(group),8):
            ids=group[k:k+8]
            width=max(len(x['ids']) for i in ids for x in inputs[i].values())
            schedule.append(dict(ids=ids,width=width,modes=list(inputs[ids[0]]),smoke=k==0))
    assert sum(len(b['ids'])*len(b['modes']) for b in schedule)==2247
    for name,obj in [('inputs',inputs),('meta',meta),('schedule',schedule)]:put(D/(name+'.json'),obj)
    if not (D/'link.json').exists():put(D/'link.json',{i:secrets.token_hex(12) for i in range(400)})
    assert len(set(read(D/'link.json').values()))==400
    log('passed all identity, width and template checks',len(schedule),max(b['width'] for b in schedule))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
