"""Recompute the paired statistic with integer counts, plus exploratory cluster checks."""
from pathlib import Path
import csv, hashlib, json, collections, math, sys
import numpy as np

ROOT=Path(__file__).resolve().parent
Q=ROOT/'private'
B=ROOT.parent/'history_acl_v4'/'private'
def read(p):
    return json.loads(p.read_bytes())
def verified(p,h):
    assert hashlib.sha256(p.read_bytes()).hexdigest()==h
    return read(p)
def write(p,rows):
    with p.open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def main(m):
    cases,grp=(verified(B/k,read(ROOT/'data.json')['archive'][k]) for k in ('N.cases','N.groups'))
    assert len(cases)==len(grp)==len({r['source_id'] for r in cases})==562
    report={}
    seedmap={}
    for r in csv.DictReader((ROOT/f'{m}_seed.csv').open()):
        if r['measure']=='K_same':
            report[int(r['seed'])]=r
    assert len(report)==read(Q/f'{m}.completed')['n']
    totals=collections.defaultdict(collections.Counter)
    for seed,arm,p,h in read(Q/f'{m}.scores'):
        rows=verified(Q/p,h)
        assert len(rows)==5620
        bycell={(r['i'],r['cell']):r for r in rows}
        assert len(bycell)==5620
        assert all(r['Y']+r['W']+r['I']==1 and r['M']<=r['I'] for r in rows)
        values=[]
        for i,x in enumerate(cases):
            v=0
            for form,sign in [('H',-1),('T',1)]:
                for same,diff in [('aa','ka'),('kk','ak')]:
                    a,b=[bycell[i,form+k] for k in (same,diff)]
                    if a['M']==b['M']:
                        continue
                    miss,other,direction=(a,b,1) if a['M'] else (b,a,-1)
                    assert miss['decl']!='-'
                    stable=miss['decl']==other['decl']
                    v+=direction*sign*stable
                    c=totals[arm,form,direction]
                    absent=miss['decl'] not in [y['action'] for y in x['history']]
                    c.update(flips=1,absent=int(absent),stable=int(stable),stable_absent=int(stable and absent),
                             stable_valid_wrong=stable*other['W'],stable_invalid=stable*other['I'],stable_correct=stable*other['Y'])
            values.append(v)
        assert math.isclose(100*sum(values)/1124,float(report[seed][arm]),abs_tol=1e-10)
        seedmap[seed,arm]=values
    z=np.asarray([[50*(j-i) for i,j in zip(seedmap[s,'fixed'],seedmap[s,'all_four'],strict=True)] for s in sorted(report)])
    assert np.allclose(z.mean(1),[float(report[s]['delta']) for s in sorted(report)])
    rr=[dict(arm=a,form=b,matched_missing=d==1,**dict(v)) for (a,b,d),v in sorted(totals.items())]
    write(ROOT/f'{m}_checks.csv',rr)
    print(rr)
    boot=[]
    for k,label in enumerate(['app_set','meta_task']):
        ix=np.unique([t[k] for t in grp],return_inverse=True)[1].flatten()
        n=len(set(ix))
        counts=np.bincount(ix)
        sums=np.array([np.bincount(ix,weights=d) for d in z])
        rng=np.random.default_rng(51231+k)
        draws=[]
        for _ in range(100):
            w=rng.multinomial(n,np.full(n,1/n),200)
            b=rng.multinomial(len(z),np.full(len(z),1/len(z)),200)/len(z)
            means=(w@sums.T)/(w@counts)[:,None]
            draws.extend(np.stack((means.mean(1),(b*means).sum(1)),axis=1))
        for name,(lo,hi) in zip(['cluster','cluster_and_seed'],np.quantile(draws,[.025,.975],axis=0).T):
            boot.append(dict(cluster=label,n=n,draw=name,pp=z.mean(),lo=lo,hi=hi))
    write(ROOT/f'{m}_cluster.csv',boot)
    print(boot)
if __name__=='__main__':
    main(sys.argv[1] if len(sys.argv)>1 else 's')
