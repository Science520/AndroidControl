"""Aggregate-only arithmetic and inference. Requires NumPy, SciPy and pandas, no model code."""
from core import *
import numpy as np
import pandas as pd
from scipy.stats import t
from itertools import product
METRICS='Y A I valid W M extra forbidden wrong truncated filtered'.split()
GROUP=['seed','arm','mode','cell']
CONDITIONS=['SF','SG','ZF','ZG']
ESTIMATES=CONDITIONS+['delta_F','delta_G','gain_S','gain_Z','Gamma']
FOCAL=['delta_G','Gamma']
def frame(rows):return pd.DataFrame(rows).to_csv(index=False,lineterminator='\n',float_format='%.15g')
def effects(v):
    sf,sg,zf,zg=v
    df,dg=zf-sf,zg-sg
    gs,gz=sg-sf,zg-zf
    assert np.array_equal(dg-df,gz-gs)
    return dict(zip(ESTIMATES,[sf,sg,zf,zg,df,dg,gs,gz,dg-df]))
def stats(nums,denom,focal):
    a=np.asarray(nums,dtype=np.int64)
    assert a.shape==(8,)
    x=a*100./denom
    avg=x.mean();deg=bool(np.ptp(a)==0)
    se=0. if deg else x.std(ddof=1)/np.sqrt(8.)
    half=t.ppf(.975,7)*se
    loo=(x.sum()-x)/7
    out=dict(mean=avg,lo=avg-half,hi=avg+half,positive=int((a>0).sum()),negative=int((a<0).sum()),zero=int((a==0).sum()),loo_min=loo.min(),loo_max=loo.max(),degenerate=deg)
    if focal:
        signs=np.array(list(product([-1,1],repeat=8)))
        out.update(p=2*t.sf(abs(avg/se),7) if se else float(avg==0),
                   sign_flip_p=np.mean(np.abs(signs@a)>=abs(a.sum())))
    return out
def tabulate(counts):
    assert len(counts)==160 and (counts.n==400).all() and not counts.duplicated(GROUP).any()
    assert (counts.Y+counts.W+counts.I==400).all() and (counts.M<=counts.I).all() and (counts.valid+counts.I==400).all()
    assert (counts.extra==counts.forbidden).all() and (counts.filtered>=counts.Y).all()
    assert ((counts[METRICS]>=0)&(counts[METRICS]<=400)).all().all()
    lookup=counts.set_index(GROUP)
    seeds=[];summary=[];focals=[]
    for family,cells in FAM.items():
        denom=len(cells)*400
        for metric in METRICS:
            v=np.array([[sum(lookup.at[(s,a,m,c),metric] for c in cells) for s in SEEDS] for a,m in CONDITIONS],dtype=np.int64)
            table=effects(v)
            for i,s in enumerate(SEEDS):
                seeds.append(dict(family=family,seed=s,metric=metric,**{k:z[i]*100./denom for k,z in table.items()}))
            for k,nums in table.items():
                focal=metric=='Y' and k in FOCAL
                row=dict(family=family,metric=metric,estimate=k,**stats(nums,denom,focal))
                summary.append(row)
                if focal:focals.append(row)
    assert len(focals)==4
    floor=0.
    for i,row in enumerate(sorted(focals,key=lambda r:r['p'])):
        floor=max(floor,min(1.,row['p']*(4-i)))
        row['holm']=floor
    return {'seed_effects.csv':frame(seeds),'contrasts.csv':frame(summary),'focal.csv':frame(focals)}
def boot(v):
    # v is four conditions by eight seeds by 400 episodes. Entries sum cells within family.
    assert v.shape==(4,8,400)
    return np.stack([v[3]-v[1],(v[3]-v[2])-(v[1]-v[0])])
def resample(stack,draws=10000):
    rng=np.random.default_rng(20261230)
    samples=[]
    # One pair of multinomial weight vectors per draw, shared across all families and conditions.
    for k in range(0,draws,100):
        n=min(draws-k,100)
        s=rng.multinomial(8,np.full(8,1/8),size=n)
        i=rng.multinomial(400,np.full(400,1/400),size=n)
        samples.append(np.einsum('bs,bj,ksj->bk',s,i,stack,optimize=True)/3200)
    return np.vstack(samples)
def crossed(v):
    stack=np.concatenate([boot(v[k])*100./len(cs) for k,cs in FAM.items()])
    draws=resample(stack)
    out=[]
    for j,(fam,contrast) in enumerate(product(FAM,FOCAL)):
        lo,hi=np.quantile(draws[:,j],[.025,.975])
        out.append(dict(family=fam,estimate=contrast,mean=stack[j].mean(),lo=lo,hi=hi,draws=len(draws),seed=20261230))
    return frame(out),frame(pd.DataFrame(draws,columns=[f+'_'+k for f,k in product(FAM,FOCAL)]))
def aggregate_verify(folder):
    counts=pd.read_csv(folder/'counts.csv')
    for name,content in tabulate(counts).items():assert content==(folder/name).read_text(),name
    import io
    focal=pd.read_csv(folder/'focal.csv')
    draws=pd.read_csv(folder/'bootstrap_draws.csv')
    b=pd.read_csv(folder/'bootstrap.csv')
    assert len(draws)==10000 and len(b)==4
    for r in b.itertuples():
        f=focal[(focal.family==r.family)&(focal.estimate==r.estimate)].iloc[0]
        assert np.isclose(f['mean'],r.mean)
        assert np.allclose(draws[r.family+'_'+r.estimate].quantile([.025,.975]),[r.lo,r.hi])
    log('aggregate-only verification passed',len(counts),'groups',len(draws),'crossed draws')
if __name__=='__main__':aggregate_verify(Path(sys.argv[1]) if len(sys.argv)>1 else O)
