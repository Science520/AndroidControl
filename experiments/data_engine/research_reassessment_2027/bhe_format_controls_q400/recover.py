"""Reconcile the full archives with original signatures before any selection."""
from study import *
from scoring import literal
from render9 import CELLS
import csv,collections
from transformers import AutoTokenizer
MET='Y A I M extra filtered W truncated wrong status wait'.split()
def main(g,t):
    assert os.environ['CUDA_VISIBLE_DEVICES']==''
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    data=read(Q/'b.eval');cs=read(Q/'Q2.cases')
    assert all(digest(Q/f)==read(V/'manifest9.json')['private/'+f] for f in ['b.eval','Q2.gold','Q2.cases','Q2.index'])
    gold=read(Q/'Q2.gold')
    assert len(gold)==400 and set(gold)=={x['source_id'] for x in cs}
    counts={(int(x['seed']),x['arm'],x['cell']):x for x in csv.DictReader((V/'counts9_b.csv').open())}
    ref={(z['seed'],z['arm'],z['cell'],z['i']):z for z in map(json.loads,(g/'reference_F.jsonl').open())}
    assert len(ref)==32000
    pins=read(g/'source_hashes.json')
    rows=[];checks=[];expected=collections.Counter()
    for s in SEEDS:
        for a in 'SZ':
            p=adapter(s,a).parent
            assert digest(p/'outputs')==pins[str((p/'outputs').relative_to(A))]
            scores=read(p/'scores')
            assert len(scores)==len(data)==4432
            totals=collections.defaultdict(collections.Counter)
            for x,v,l in zip(data,scores,(p/'outputs').open(),strict=True):
                h=x['cell']
                if x['folder']!='Q2' or h not in {f'Q{k}' for k in range(1,10)}:continue
                i=x['i'];c=cs[i]
                assert (v['panel'],v['cell'],v['i'])==('Q2',h,i) and c['sha']==x['sha']
                sig,ids,text=json.loads(l)
                assert sig==sha(dump(x)) and tok.decode(ids,skip_special_tokens=True)==text
                cap=ids[-1] not in ENDS
                assert 0<len(ids)<=96 and not ENDS.intersection(ids[:-1]) and (not cap or len(ids)==96)
                z=checked_score(text,CELLS[h][2],gold[c['source_id']],cap)
                assert all(z[k]==v[k] for k in MET+['decl'] if k!='truncated')
                key=(s,a,h,i)
                if h in ('Q3','Q4','Q5','Q6','Q7'):
                    r=ref.pop(key)
                    assert all(z[k]==r[k] for k in MET+['decl'])
                totals[h].update({k:z[k] for k in MET});totals[h]['n']+=1
                rows.append(dict(seed=s,arm=a,cell=h,i=i,literal=literal(text,cap),**z))
            assert len(totals)==9
            for h,m in totals.items():
                assert m['n']==400 and all(int(counts[s,a,h][k])==m[k] for k in 'Y M extra filtered I A wait wrong'.split())
                checks.append(dict(seed=s,arm=a,cell=h,checked=400,reference=400 if h in ('Q3','Q4','Q5','Q6','Q7') else 0,discrepancies=0))
        log('v9 matched',s,len(rows))
    assert not ref and len(rows)==57600
    put(D/'v9.jsonl',''.join(dump(x)+'\n' for x in rows));put(D/'reconciliation.json',checks)
    for source,name,f,n in [(t,'transfer','scores.jsonl',1312),(g,'grammar','scored.jsonl',64000)]:
        values={(r['seed'],r['arm'],r.get('mode','F'),r['cell'],r['i']):r for r in map(json.loads,(source/f).open())}
        assert len(values)==n
        new=[]
        for rel,sign in read(source/'production.seal').items():
            assert digest(source/rel)==sign
            b=read(source/rel)
            for r in b['rows']:
                key=b['seed'],b['arm'],b['mode'] if source==g else 'F',r['cell'],r['i']
                z=values.pop(key)
                assert r['sig']==z['sig'] and r['screen']==cs[r['i']]['sha'] and r['cap']==bool(z['truncated'])
                new.append(dict(z,literal=literal(r['text'],r['cap'])))
        assert not values
        put(D/(name+'.jsonl'),''.join(dump(x)+'\n' for x in new));log('linked',name,n)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
