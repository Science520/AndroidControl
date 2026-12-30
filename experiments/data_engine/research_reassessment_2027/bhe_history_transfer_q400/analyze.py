"""All primary and descriptive contrasts fixed before decoding."""
from core import *
import numpy as np, pandas as pd, scipy, statsmodels
from scipy import stats
from statsmodels.stats.multitest import multipletests
M=['Y','A','I','M','extra','filtered','truncated','W']
E=['d_S','d_Z','D','gap_R','gap_N']
def save(name,frame):
    put(O/(name+'.csv'),frame.to_csv(index=False,lineterminator='\n',float_format='%.12g'))
def main():
    assert digest(D/'scores.jsonl')==read(O/'scoring.json')['score']
    x=pd.DataFrame([json.loads(l) for l in (D/'scores.jsonl').read_text().splitlines()])
    ids=read(O/'freeze.json')['eligible'];n=len(ids)
    assert len(x)==32*n and set(x.i)==set(ids) and not x.duplicated(['seed','arm','cell','i']).any()
    for name,by in [('per_seed',['seed','arm','cell']),('aggregate',['arm','cell'])]:
        g=x.groupby(by)
        out=g[M].sum();out.insert(0,'n',g.size())
        for k in M:out[k+'_rate']=out[k]/out.n
        save(name,out.reset_index())
    save('errors',x.groupby(['arm','cell','err']).size().reset_index(name='count'))
    def Y(a,h):
        z=x[(x.arm==a)&(x.cell==h)].pivot(index='seed',columns='i',values='Y').loc[list(SEEDS),ids]
        assert z.isin([0,1]).all().all()
        return z.to_numpy(dtype=np.int64)
    sr,sn,zr,zn=[Y(a,h) for a in 'SZ' for h in 'RN']
    values=np.stack([sn-sr,zn-zr,(zn-zr)-(sn-sr),zr-sr,zn-sn])
    assert np.array_equal(values[2],values[4]-values[3])
    raw=pd.DataFrame(dict(seed=list(SEEDS),n=n))
    for name,arr in zip(['SR','SN','ZR','ZN']+E,[sr,sn,zr,zn,*values],strict=True):
        raw[name+'_count']=arr.sum(1);raw[name+'_pp']=arr.mean(1)*100
    for arm,m in [('S',values[0]),('Z',values[1])]:
        raw[arm+'_gains']=(m==1).sum(1);raw[arm+'_losses']=(m==-1).sum(1)
    save('paired_seeds',raw)
    rng=np.random.Generator(np.random.PCG64(20261230))
    ws=rng.multinomial(8,np.ones(8)/8,size=10000)
    we=rng.multinomial(n,np.ones(n)/n,size=10000)
    draws=np.einsum('bs,kse,be->bk',ws,values,we,optimize=True)
    put(D/'draws.json',dump(draws.tolist()))
    limits=np.percentile(draws*(100/(8*n)),[2.5,97.5],axis=0)
    rows=[];p=[]
    for j,k in enumerate(E):
        v=values[j].sum(1)*(100/n)
        mean=v.mean();half=stats.t.ppf(.975,7)*stats.sem(v)
        row=dict(contrast=k,n=n,seeds=8,estimate_pp=mean,lo=mean-half,hi=mean+half,boot_lo=limits[0,j],boot_hi=limits[1,j],positive=int((v>0).sum()),negative=int((v<0).sum()),ties=int((v==0).sum()))
        if k in ['d_S','D']:
            if np.ptp(v)==0:
                row.update(p=1. if mean==0 else None,degenerate=True)
            else:
                res=stats.ttest_1samp(v,0,alternative='two-sided')
                row.update(t=res.statistic,p=res.pvalue,degenerate=False)
            p.append(row['p'] if row['p'] is not None else 1.)
        rows.append(row)
    adj=multipletests(p,method='holm')[1]
    for j,i in enumerate([0,2]):
        if rows[i]['p'] is not None:rows[i]['holm']=adj[j]
    save('estimates',pd.DataFrame(rows))
    put(O/'analysis.json',dict(n=n,draws=10000,draws_sha256=digest(D/'draws.json'),pcg64=20261230,python=sys.version,
        packages={p.__name__:p.__version__ for p in [np,pd,scipy,statsmodels]}))
    log('paired analysis complete',n)
if __name__=='__main__':main()
