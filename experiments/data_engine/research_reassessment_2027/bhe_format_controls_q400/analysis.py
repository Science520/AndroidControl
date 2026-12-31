"""Fixed estimands. Requires a site-local paired table. No raw text is needed."""
import numpy as np
import pandas as pd
from scipy.stats import t
from itertools import product
SEEDS=list(range(5116,5124))
MET='Y I W A M E filtered truncated status unknown arg'.split()
STRATA=['named','other','none']
SIZE={'named':41,'other':262,'none':97}
POPS={'all':STRATA,'named':['named'],'rest':['other','none'],'tap':['named','other'],'other':['other'],'none':['none']}
FLIP=np.array(list(product([-1,1],repeat=8)))
def stat(x,focal=False):
    x=np.asarray(x,float);assert x.shape==(8,)
    mean=x.mean();sd=x.std(ddof=1)/np.sqrt(8)
    half=t.ppf(.975,7)*sd
    z=dict(pp=mean,lo=mean-half,hi=mean+half,pos=(x>1e-10).sum(),neg=(x< -1e-10).sum(),tie=(abs(x)<=1e-10).sum())
    z.update({f's{s}':v for s,v in zip(SEEDS,x)})
    z.update({f'omit{s}':(8*mean-v)/7 for s,v in zip(SEEDS,x)})
    if focal:
        z.update(p=2*t.sf(abs(mean/sd),7) if np.ptp(x)>1e-10 else np.nan,
                 flip=(abs(FLIP@x)>=abs(x.sum())-1e-9).mean())
    return z
def adjust(df):
    ids=df.index[df.test!=''].tolist()
    if ids:
        assert len(ids)==4
        last=0.
        for j,i in enumerate(sorted(ids,key=lambda i:df.p.fillna(1)[i])):
            last=min(1,max(last,(4-j)*df.p.fillna(1)[i]))
            df.loc[i,'holm']=last
    return df
def weights():
    rng=np.random.Generator(np.random.PCG64(20261231))
    sw=rng.multinomial(8,[1/8]*8,size=10000)
    for g,n in SIZE.items():
        ew=rng.multinomial(n,[1/n]*n,size=10000)
        yield g,(sw[:,:,None]*ew[:,None,:]).reshape(10000,-1).astype(float)
def cells(df):
    assert (df.Y+df.I+df.W==1).all() and (df.M<=df.I).all()
    assert df[MET].isin([0,1]).all().all()
    labels=['run','decoder','template','arm']
    counts={};draws={}
    for g,w in weights():
        cols=[];arrays=[]
        for keys,raw in df[df.group==g].groupby(labels):
            b=raw.sort_values(['seed','case'])
            assert (b.seed.to_numpy()==np.repeat(SEEDS,SIZE[g])).all()
            ids=b['case'].unique()
            assert len(ids)==SIZE[g] and np.array_equal(b['case'],np.tile(ids,8))
            if arrays:assert np.array_equal(ids,prev)
            prev=ids
            x=b[MET].to_numpy(dtype=float);cols.extend([keys+(g,m) for m in MET]);arrays.append(x)
            for j,m in enumerate(MET):counts[keys+(g,m)]=x[:,j].reshape(8,-1).sum(1)
        if arrays:
            out=w@np.concatenate(arrays,axis=1)
            for col,v in zip(cols,out.T,strict=True):draws[col]=v.copy()
    return counts,draws
def evaluate(df):
    counts,draws=cells(df)
    estimates=[];summary=[];seeds=[];base={}
    for key in sorted(set(k[:4] for k in counts)):
        run,d,h,a=key
        for pop,gs in POPS.items():
            if not all(key+(g,'Y') in counts for g in gs):continue
            n=sum(SIZE[g] for g in gs)
            rec=dict(run=run,decoder=d,template=h,arm=a,pop=pop)
            rows=[dict(rec,seed=s,n=n) for s in SEEDS]
            r=dict(rec,n=n*8)
            for m in MET:
                keys=[key+(g,m) for g in gs]
                totals=sum(counts[k] for k in keys)
                seed=totals*100/n
                boot=sum(draws[k] for k in keys)*100/(8*n)
                base[key+(pop,m)]=(seed,boot)
                stats=stat(seed)
                for row,v in zip(rows,totals):row[m]=int(v);row[m+'_pct']=v*100/n
                r[m]=int(totals.sum());r[m+'_pct']=stats['pp']
                r[m+'_lo']=stats['lo'];r[m+'_hi']=stats['hi']
                r[m+'_blo'],r[m+'_bhi']=np.quantile(boot,[.025,.975])
            summary.append(r);seeds.extend(rows)
    def effect(run,d,pop,h,k,a,m,var='format',test=''):
        # h minus k. For selection the named cohort is compared with other.
        def vec(arm):
            x=base[run,d,h,arm,pop,m]
            if var=='arm':y=base[run,d,h,'S',pop,m]
            elif var=='selection':y=base[run,d,h,arm,k,m]
            elif var=='decoder':y=base[run,'F',h,arm,pop,m]
            else:y=base[run,d,k,arm,pop,m]
            return np.array(x[0]-y[0]),np.array(x[1]-y[1])
        if a in ['S','Z']:v,b=vec(a)
        else:
            x,y=vec(a[0]);u,w=vec(a[2]);v=x-u;b=y-w
        estimates.append(dict(run=run,decoder=d,pop=pop,kind=var,left=h,right=k,arm=a,metric=m,test=test,
                              **stat(v,bool(test)),**dict(zip(['boot_lo','boot_hi'],np.quantile(b,[.025,.975])))))
    for r in summary:
        run,d,p,h,a=[r[k] for k in ['run','decoder','pop','template','arm']]
        if a!='Z':continue
        for m in ['Y','I','M','E','A','filtered']:
            effect(run,d,p,h,h,'Z',m,'arm')
            if p=='named' and (run,d,h,'Z','other',m) in base:
                for arm in ['S','Z','Z-S']:
                    for ref in ['other','rest']:effect(run,d,p,h,ref,arm,m,'selection')
            if d=='G':
                for arm in ['S','Z','Z-S']:effect(run,d,p,h,h,arm,m,'decoder')
    def fmt(run,d,p,pairs,metrics):
        for h,k in pairs:
            for m in metrics.split():
                for a in ['S','Z','S-Z']:
                    test=''
                    if run=='P1' and a!='Z':
                        if (p,h,k,m)==('tap','TJ','TP','M'):test='L_'+a
                        if (p,h,k,m)==('all','IN','OUT','E'):test='K_'+a
                    effect(run,d,p,h,k,a,m,test=test)
    if 'P1' in set(df.run):
        for pop in ['tap','named']:
            pairs=[('TJ','TP'),('Q4','TJ'),('Q4','R'),('TJ','R'),('TP','R')]
            if pop=='named':pairs+=[('TJ','N'),('TP','N'),('N','R'),('Q4','N'),('R','N')]
            fmt('P1','F',pop,pairs,'M I A Y E W')
        for pop in ['all','named','other','rest','tap']:
            fmt('P1','F',pop,[('IN','OUT'),('IN','R'),('OUT','R')],'E status unknown I A Y filtered M W')
    if 'RN' in set(df.run):
        fmt('RN','F','named',[('N','R')],'Y I M A W')
        effect('RN','F','named','N','R','Z-S','Y')
        for run in ['V9','GR']:
            for d in (['F','G'] if run=='GR' else ['F']):
                fmt(run,d,'named',[('Q4','Q7')],'I M E A Y')
    return pd.DataFrame(summary),pd.DataFrame(seeds),adjust(pd.DataFrame(estimates))
