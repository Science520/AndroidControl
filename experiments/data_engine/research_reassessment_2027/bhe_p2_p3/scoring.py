"""Isolated CPU scoring. The raw output root must be sealed before a join."""
from study import *
from measure import strict,tests
from formats import *
from collections import Counter
def score(old):
    assert not os.environ.get('CUDA_VISIBLE_DEVICES')
    ledger=read(D/'production.seal')
    assert set(ledger)=={str(p.relative_to(D)) for p in (D/'production').glob('*/*.json')}
    tests(True)
    cases=read(D/'cases');refs=read(D/'references')
    counts=Counter();keys=set()
    def record(m,p,s,a,h,i,block,text,cap,ids):
        x=cases[p][i];y=refs[p][x['source_id']]
        z=strict(text,h,y,cap,x['history'],True)
        key=(m,p,s,a,h,i)
        assert key not in keys;keys.add(key);counts[m,p,block]+=1
        return dict(model=m,panel=p,seed=s,arm=a,cell=h,i=i,block=block,output=sha(dump(ids)),**z)
    def produce():
        for f,d in ledger.items():
            assert digest(D/f)==d
            r=read(D/f)
            for v in r['rows']:
                yield record(r['model'],r['panel'],r['seed'],r['arm'],r['cell'],v['i'],r['block'],v['text'],v['cap'],v['ids'])
        assert len(keys)==239784
    put(D/'scores.jsonl',''.join(dump(v)+'\n' for v in produce()))
    assert digest(old/'scores.jsonl')=='da526ee93c88e0d566ac5f5233117ad42d36a2092a6245ae822aed245384ab23'
    prior={(r['seed'],r['arm'],r['cell'],r['i']):r for r in rows(old/'scores.jsonl')}
    assert len(prior)==35952
    archived=[];checked=set()
    for f,d in read(old/'production.seal').items():
        assert digest(old/f)==d
        r=read(old/f)
        for v in r['rows']:
            k=(r['seed'],r['arm'],v['cell'],v['i'])
            assert k not in checked;checked.add(k)
            x=prior[k]
            z=record('q','A',*k,2,v['text'],v['cap'],v['ids']) if k[2]!='N' else strict(v['text'],'R',refs['A'][cases['A'][k[-1]]['source_id']],v['cap'],cross=True)
            for t in 'A Y I W M filtered status Y10 Y20'.split():assert x[t]==z[t],t
            assert x['extra']==z['E'] and x['truncated']==z['cap']
            if k[2]!='N':archived.append(z)
    assert checked==prior.keys() and len(archived)==35296
    put(D/'reused.jsonl',''.join(dump(z)+'\n' for z in archived))
    put(D/'scores.seal',{f:digest(D/f) for f in ('production.seal','scores.jsonl','reused.jsonl')})
    log('verified',counts)
if __name__=='__main__':score(Path(sys.argv[1]))
