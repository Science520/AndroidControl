"""CPU-only join, after paired coverage and immutable seal checks. No pilot outcomes."""
from core import *
from collections import Counter,defaultdict
from transformers import AutoTokenizer
from render9 import CELLS,KEYS
from grammar9 import schema

def verified_predictions():
    assert RUN and os.environ.get('CUDA_VISIBLE_DEVICES')==''
    seal=D/'production.seal'
    final=read(O/'production.json')
    assert final['seal']==digest(seal) and final['count']==64000
    cfg=digest(O/'freeze.json')
    assert cfg==final['config']==read(O/'production_settings.json')['config']
    assert read(D/'manifest.json')['stage']=='sealed'
    for f,h in read(O/'freeze.json')['code'].items():assert digest(B/f)==h
    for f,h in read(O/'freeze.json')['inputs'].items():assert digest(O/f)==h
    pins=read(D/'source_hashes.json')
    assert digest(D/'source_hashes.json')==read(O/'audit.json')['private_hash_index']
    for f,h in pins.items():
        if f.endswith(('.py','.json','.eval','.cases','.csv')):assert digest(A/f)==h
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    src=dict(subset('production'))
    w={(x['seed'],x['arm']):x['weight'] for x in read(O/'adapters.json')}
    cards=read(D/'assignment.json')
    results={};paired=defaultdict(set);count=Counter()
    batches=read(seal)
    assert len(batches)==8000
    for n,(f,h) in enumerate(sorted(batches.items()),1):
        p=D/f
        assert p.is_relative_to(D/'production') and digest(p)==h
        b=read(p)
        s,a,m=b['seed'],b['arm'],b['mode']
        assert s in SEEDS and a in ('S','Z') and m in ('F','G') and b['stage']=='production'
        assert p==D/'production'/str(s)/(a+m)/('%04d.json'%b['batch'])
        assert b['run']==RUN and b['device']==cards[s%2]['uuid'] and b['weight']==w[s,a] and b['config']==cfg
        assert len(b['rows'])==8
        assert b['generated']==sum(len(z['ids']) for z in b['rows'])
        for offset,r in enumerate(b['rows']):
            j,c,i=r['index'],r['cell'],r['i'];x=src[j]
            assert (c,i,r['screen'])==(x['cell'],x['i'],x['sha']) and r['sig']==sha(dump(x))
            ids,text=r['ids'],r['text']
            assert r['hash']==sha(dump([ids,text]))
            assert 0<len(ids)<=96 and not ENDS.intersection(ids[:-1]) and tok.decode(ids,skip_special_tokens=True)==text
            assert r['cap']==(ids[-1] not in ENDS) and r['eos']!=r['cap'] and (not r['cap'] or len(ids)==96)
            assert (m=='F' and r['callbacks']==0) or (m=='G' and r['callbacks']>=len(ids))
            key=s,a,m,c,i
            assert key not in results
            results[key]=r
            count[s,a,m,c]+=1
            paired[s,c,i].add((r['sig'],b['batch'],offset,b['width'],b['device']))
        if n%1000==0:log('independent raw verification',n,len(results))
    assert len(results)==64000 and len(count)==160 and set(count.values())=={400} and len(paired)==16000 and all(len(t)==1 for t in paired.values())
    put(O/'coverage.json',dict(rows=64000,groups=160,group_n=400,paired=16000,unique=True,identical_signatures_batch_width_device=True,seal=final['seal']))
    return results,src,tok,pins

def main():
    results,src,tok,pins=verified_predictions()
    log('paired seal verified, scoring enabled')
    assert digest(Q/'Q2.gold')==read(O/'audit.json')['anchors']['private/Q2.gold']
    cases=read(Q/'Q2.cases');gold=read(Q/'Q2.gold')
    assert len(gold)==400 and set(gold)=={x['source_id'] for x in cases}
    problems=[];rows=[];historical=[]
    for s in SEEDS:
        for a in 'SZ':
            raw=adapter(s,a).parent/'outputs'
            assert digest(raw)==pins[str(raw.relative_to(A))]
            with raw.open() as h:old={j:json.loads(line) for j,line in enumerate(h) if j in src}
            assert len(old)==2000
            for j,x in src.items():
                i=x['i'];c=x['cell'];u=cases[i];o=CELLS[c][2]
                assert x['sha']==u['sha']
                y=gold[u['source_id']]
                sig,ids,txt=old[j]
                assert sig==sha(dump(x)) and tok.decode(ids,skip_special_tokens=True)==txt
                assert 0<len(ids)<=96 and not ENDS.intersection(ids[:-1]) and (len(ids)==96 or ids[-1] in ENDS)
                oz=checked_score(txt,o,y,ids[-1] not in ENDS)
                historical.append(dict(seed=s,arm=a,cell=c,i=i,**oz))
                for m in 'FG':
                    r=results[s,a,m,c,i]
                    z=checked_score(r['text'],o,y,r['cap'])
                    assert z['Y']+z['I']+z['W']==1 and z['M']<=z['I']
                    if m=='G' and (z['I'] or not schema(KEYS[o]).fullmatch(r['text'])):
                        problems.append(dict(seed=s,arm=a,cell=c,i=i,err=z['err'],cap=r['cap'],schema=bool(schema(KEYS[o]).fullmatch(r['text'])),index=j))
                    rows.append(dict(seed=s,arm=a,mode=m,cell=c,i=i,sig=r['sig'],**z,
                        same_ids=int(ids==r['ids']) if m=='F' else None,same_text=int(txt==r['text']) if m=='F' else None))
        log('triple-scored cumulative replies',len(rows),'archived',len(historical))
    put(D/'scored.jsonl',''.join(dump(z)+'\n' for z in rows))
    put(D/'reference_F.jsonl',''.join(dump(z)+'\n' for z in historical))
    put(D/'violations.json',problems)
    put(O/'scoring.json',dict(new=len(rows),archive=len(historical),scored=digest(D/'scored.jsonl'),reference=digest(D/'reference_F.jsonl'),violations=len(problems),reasons=dict(Counter(z['err'] for z in problems)),code=digest(Path(__file__))))
    log('completed CPU scoring, flagged grammar rows',len(problems))
if __name__=='__main__':main()
