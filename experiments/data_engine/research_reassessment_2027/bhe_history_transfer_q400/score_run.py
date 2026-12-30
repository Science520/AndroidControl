"""Recheck every sealed batch in a separate CPU process before opening the v9 references."""
from core import *
from transformers import AutoTokenizer
from collections import Counter
from execute import batches

def verify():
    assert RUN and os.environ['CUDA_VISIBLE_DEVICES']=='' and read(D/'manifest.json')['stage']=='sealed'
    cfg=digest(O/'freeze.json')
    frozen=read(O/'freeze.json')
    for f,h in frozen['code'].items():assert digest(B/f)==h
    for f,h in frozen['inputs'].items():assert digest(O/f)==h
    assert digest(D/'assignment.json')==frozen['assignment']
    assert digest(D/'source_hashes.json')==read(O/'audit.json')['private_hash_index']
    for f,h in read(D/'source_hashes.json').items():
        if f.endswith(('.py','.json','.eval','.cases','.csv')):assert digest(A/f)==h
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    results={}
    for stage in ['smoke','production']:
        info=read(O/(stage+'.json'));seal=D/(stage+'.seal')
        assert cfg==info['config'] and info['seal']==digest(seal)
        sealed=read(seal);seen=set();positions={}
        for p,b in batches(stage,cfg):
            assert digest(p)==sealed[str(p.relative_to(D))]
            for offset,r in enumerate(b['rows']):
                assert tok.decode(r['ids'],skip_special_tokens=True)==r['text']
                s,a,h,i=b['seed'],b['arm'],b['mode'],r['i']
                key=(s,a,h,i)
                assert key not in seen
                seen.add(key)
                loc=(b['device'],b['batch'],offset)
                assert positions.setdefault((s,i),loc)==loc
                if stage=='production':results[key]=r
        assert len(seen)==info['count']==4*len(positions)
    assert len(results)==32*len(frozen['eligible'])
    log('verified sealed responses',len(results))
    return results

def score():
    results=verify()
    assert digest(Q/'Q2.gold')==read(V/'manifest9.json')['private/Q2.gold']=='2c6aac90d84d7fb0cf014d5c0e225337f75c448c7135d6fbfcf28566d4a836e9'
    cs=read(Q/'Q2.cases');gold=read(Q/'Q2.gold')
    assert len(gold)==400 and set(gold)=={x['source_id'] for x in cs}
    rows=[]
    for (s,a,h,i),r in sorted(results.items()):
        y=gold[cs[i]['source_id']]
        z=checked_score(r['text'],'a',y,r['cap'])
        assert z['Y']+z['I']+z['W']==1 and z['M']<=z['I']
        rows.append(dict(seed=s,arm=a,cell=h,i=i,sig=r['sig'],**z))
    put(D/'scores.jsonl',''.join(dump(z)+'\n' for z in rows))
    put(O/'scoring.json',dict(seal=digest(D/'production.seal'),score=digest(D/'scores.jsonl'),reference=digest(Q/'Q2.gold'),checked=len(rows),errors=Counter(z['err'] for z in rows)))
    log('strict and independent agreement',len(rows))
if __name__=='__main__':score()
