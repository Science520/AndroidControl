"""Paired inference on complete cohorts. Keep all policy rows nested in their episodes."""
from v2 import *
import numpy as np
from stats import estimate,draws
def matrix(ph):
    d=proof(ph)
    res=read(d/'replay.json')
    assert res['metrics']==digest(d/'metrics.json')
    records=read(d/'metrics.json')
    policies=[0] if nine(ph) else list(SEEDS)
    labels=C_ARMS if ph.startswith('C') else ARMS
    features=[z for z in records[0] if z not in ('a','i','s')]
    arr={a:{f:np.full((len(policies),1000),-1,dtype=np.int16) for f in features} for a in labels}
    for row in records:
        j=policies.index(row['s']);i=row['i'];x=arr[row['a']]
        assert 0<=i<1000 and x['Y'][j,i]==-1
        for f in features:x[f][j,i]=row[f]
    assert all(np.isin(v,[0,1]).all() for a in arr.values() for v in a.values())
    return arr
def recommend(e):
    return dict(event_interaction=e['I_event']['lo']>0,kind_positive=e['I_kind']['pp']>0,
                type_gain=e['Y_T_event-T']['lo']>0,full_noninferiority=e['Y_H_event-H']['lo']>-2)
def contrasts(a,isC):
    y={k:v['Y'] for k,v in a.items()};i={k:v['I'] for k,v in a.items()}
    delta={'Y_H-D':y['H']-y['D'],'Y_H-T':y['H']-y['T'],'Y_T-D':y['T']-y['D']}
    if isC:
        for alias in ('event','kind'):
            h='H_'+alias;t='T_'+alias
            for code,feature in [('I','I'),('omission','omission'),('action_only','action_only_error')]:
                u={k:v[feature] for k,v in a.items()}
                delta[code+'_'+alias]=u['T']-u[t]-u['H']+u[h]
            for k,m in [(t,'T'),(h,'H'),(t,'D')]:
                delta['Y_'+k+'-'+m]=y[k]-y[m]
            for k,m in [('T',t),('H',h)]:delta['I_'+k+'-'+m]=i[k]-i[m]
    else:
        for k,m in [('H','R2'),('H','U2'),('H','HR'),('T','TR')]:delta['Y_'+k+'-'+m]=y[k]-y[m]
        delta['order_interaction']=delta['Y_H-HR']-delta['Y_T-TR']
    return delta
def interval(x,idx):
    e=estimate(x,idx)
    # Verify the index bootstrap by independent weighted episode totals.
    w=weights(len(idx[0]))
    lo,hi=np.percentile(w@x.astype(np.int32).sum(0,dtype=np.int32),[2.5,97.5])*100/x.size
    assert [lo,hi]==[e['lo'],e['hi']]
    assert int(x.sum())==e['net']
    return e
from functools import lru_cache
@lru_cache(2)
def weights(n):
    gen=np.random.default_rng(20261216)
    return np.array([np.bincount(gen.choice(n,n,replace=True),minlength=n) for _ in range(10000)],dtype=np.int32)
def analyze(tag):
    isC=tag.startswith('C')
    phases=[tag] if isC else ['B3','B9']
    assert tag in ('C3','C9','B')
    for ph in phases:proof(ph)
    if not isC:
        assert read(F/'gate_dev_v2.json')['pass']
        assert all((proof(ph)/'replay.json').exists() for ph in phases)
    idx=draws(1000);mask=np.ones(1000,dtype=bool)
    for ph in phases:
        assert digest(P/f'{ph}.mask')==read(F/f'{ph}_tokens.json')['mask']
        mask &= np.array(read(P/f'{ph}.mask'),bool)
    sub=draws(int(mask.sum())) if mask.any() else None
    diffs={};results={}
    for ph in phases:
        data=matrix(ph);effects=contrasts(data,isC);diffs[ph]=effects
        full={k:interval(x,idx) for k,x in effects.items()}
        sensitivity={k:interval(x[:,mask],sub) for k,x in effects.items() if sub is not None and (isC or k in ('Y_H-HR','Y_T-TR','order_interaction'))}
        arms={};transitions=[]
        for a,v in data.items():
            arms[a]=dict(n=v['Y'].size,**{k:int(t.sum()) for k,t in v.items()})
            for key in ('I','Y'):
                arms[a][key+'_ci']=interval(v[key],idx)
        if isC:
            for old in ('T','H'):
                for alias in ('event','kind'):
                    new=old+'_'+alias
                    p=data[old];q=data[new]
                    kind=lambda r:r['Y']*2+(1-r['I']-r['Y'])
                    lhs=kind(p);rhs=kind(q)
                    names=('invalid','valid_wrong','correct')
                    for i,j in np.ndindex(3,3):
                        transitions.append(dict(before=old,after=new,source=names[i],destination=names[j],n=int(((lhs==i)&(rhs==j)).sum())))
            tests=recommend(full)
        else:
            tests=dict(check2=full['Y_H-D']['pp']>=5 and full['Y_H-D']['lo']>0,check4=full['Y_H-R2']['lo']>0)
        results[ph]=dict(all=full,matched=sensitivity,matched_n=int(mask.sum()),arms=arms,transitions=transitions,checks=tests,
             passed=all(tests.values()),replay=digest(proof(ph)/'replay.json'))
    if not isC:
        # One zero-shot policy, paired with the adapter mean. Wins are episode-level.
        z=3*diffs['B9']['Y_H-D'][0]-diffs['B3']['Y_H-D'].sum(0)
        boot=z[idx].sum(1)*100/3000
        ci=np.quantile(boot,[.025,.975])
        results['between']=dict(pp=float(z.sum()/30),lo=float(ci[0]),hi=float(ci[1]),wins=int((z>0).sum()),losses=int((z<0).sum()),ties=int((z==0).sum()),n=1000)
    put(F/f'{tag}_results.json',results,True)
    log('analyzed',tag,'n=1000',int(mask.sum()),digest(F/f'{tag}_results.json'))
