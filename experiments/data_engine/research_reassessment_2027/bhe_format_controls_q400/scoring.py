"""Run only on a sealed stage with GPUs hidden."""
from study import *
import collections
def literal(text,cap):
    def unique(p):
        if len(dict(p))!=len(p):raise ValueError
        return dict(p)
    try:v=json.loads(text,object_pairs_hook=unique,parse_constant=lambda _:1/0)
    except (ValueError,RecursionError,ZeroDivisionError):v=None
    if cap or not isinstance(v,dict):return -1
    return int('status' in v)
def test():
    assert literal('{"action":"type","text":"status"}',False)==0
    assert literal('{"action":"type","text":"{\\"status\\": 1}"}',False)==0
    assert literal('{"status":"ok","action":"wait"}',False)==1
    for q in ['[1]','{"status":0,"status":1}','status','{"action":NaN}']:
        assert literal(q,False)==-1
    assert literal('{"status":"ok"}',True)==-1
def validate(stage):
    assert stage in ['smoke','production']
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    data=read(D/'inputs.json');sched=read(D/'schedule.json')
    cfg=read(D/'freeze.json')
    assert all(digest(D/f)==h for f,h in cfg['inputs'].items())
    assert all(digest(B/f)==h for f,h in cfg['code'].items())
    manifest={(r['seed'],r['arm']):r['weight'] for r in read(D/'adapters.json')}
    devices=read(D/'assignment.json')
    seals={};positions={};results={};tokens=0;elapsed=0;peak=0
    for s in ([5116] if stage=='smoke' else SEEDS):
        for a,h in orders(s):
            for n,b in enumerate(batches(sched,stage,h)):
                p=D/stage/str(s)/(a+h)/f'{n:04}.json'
                item=read(p);seals[str(p.relative_to(D))]=digest(p)
                assert (item['seed'],item['arm'],item['mode'],item['run'],item['stage'],item['batch'])==(s,a,h,RUN,stage,n)
                assert item['device']==devices[(s-5116)%len(devices)]['uuid']
                assert item['weight']==manifest[s,a] and item['config']==digest(D/'freeze.json')
                assert item['width']==b['width'] and item['generated']==sum(len(r['ids']) for r in item['rows'])
                elapsed+=item['generate_s'];peak=max(peak,item['allocated']);tokens+=item['generated']
                for j,(r,i) in enumerate(zip(item['rows'],b['ids'],strict=True)):
                    x=data[str(i)][h]
                    assert (r['index'],r['i'],r['cell'],r['sig'],r['screen'])==(i,i,h,sha(dump(x)),x['sha'])
                    assert r['hash']==sha(dump([r['ids'],r['text']])) and not r['callbacks']
                    assert tok.decode(r['ids'],skip_special_tokens=True)==r['text']
                    assert 0<len(r['ids'])<=96 and not ENDS.intersection(r['ids'][:-1])
                    assert r['eos']==(r['ids'][-1] in ENDS) and r['cap']!=r['eos'] and (r['eos'] or len(r['ids'])==96)
                    loc=(item['device'],b['ids'],j,b['width'])
                    assert positions.setdefault((s,i),loc)==loc and (s,a,h,i) not in results
                    results[s,a,h,i]=r
    assert len(results)==(272 if stage=='smoke' else 35952)
    assert set(seals)=={str(p.relative_to(D)) for p in (D/stage).glob('*/*/*.json')}
    put(D/(stage+'.seal'),seals)
    log('sealed',stage,len(results),len(seals),'replies/s',len(results)/elapsed,'peak GiB',peak/2**30)
    return results
def score():
    assert os.environ['CUDA_VISIBLE_DEVICES']=='' and (D/'production.seal').is_file()
    assert read(D/'manifest.json')['stage']=='sealed'
    test();raw=validate('production')
    assert digest(Q/'Q2.gold')==read(V/'manifest9.json')['private/Q2.gold']
    cs=read(Q/'Q2.cases');gold=read(Q/'Q2.gold')
    rows=[]
    for (s,a,h,i),r in sorted(raw.items()):
        y=gold[cs[i]['source_id']]
        z=checked_score(r['text'],'a',y,r['cap'])
        l=literal(r['text'],r['cap'])
        assert z['status']==int(l==1) and z['Y']+z['I']+z['W']==1 and z['M']<=z['I']
        rows.append(dict(seed=s,arm=a,cell=h,i=i,sig=r['sig'],literal=l,**z))
    put(D/'scores.jsonl',''.join(dump(x)+'\n' for x in rows))
    log('triple scored',len(rows),digest(D/'scores.jsonl'))
if __name__=='__main__':
    if sys.argv[1]=='score':score()
    elif sys.argv[1]=='test':test()
    else:validate(sys.argv[1])
