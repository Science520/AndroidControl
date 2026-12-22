"""Sensitivity to app and goal composition, paired seed effects and declared type overlap."""
import numpy as np,pandas as pd,json
from pathlib import Path
W=Path(__file__).resolve().parent
Q=W/'private'
def read(f):return json.loads(f.read_bytes())
def crossed(d,ids,seed):
    rng=np.random.default_rng(seed)
    keys,idx=np.unique(ids,return_inverse=True)
    n=len(keys)
    out=[]
    for i in range(100):
        seeds=rng.multinomial(len(d),[1/len(d)]*len(d),size=100)
        wt=rng.multinomial(n,[1/n]*n,size=100)[:,idx]
        out.extend(np.sum((seeds@d)*wt,axis=1)/len(d)/wt.sum(axis=1))
    return np.quantile(out,[.025,.975])
def supplemental():
    groups=read(Q/'Q2.groups')
    strata={'template':[g[1] for g in groups],'app':['|'.join(g[0]) for g in groups]}
    x={};flags=[];shown=[]
    for path in sorted(Q.glob('bc*-1/launch.json')):
        for job,t in read(path)['tasks'].items():
            df=pd.DataFrame(read(path.parent/job/'scores'))
            seed,arm=t['seed'],t['c']
            d=df[df.panel=='dev']
            assert len(d)==32
            valid=int(32-d.I.sum());hits=int((d.Y*d.click).sum())
            flags.append(dict(seed=seed,arm=arm,valid=valid,hits=hits,agreement=d.Y.sum(),
                          flag=valid<31 or d.Y.sum()<18 or 10*hits<3*d.click.sum()))
            d=df[df.panel=='Q2']
            for (c,b),u in d.groupby(['cell','shown']):
                shown.append(dict(seed=seed,arm=arm,cell=c,shown=b,n=len(u),M=u.M.sum(),extra=u.extra.sum(),Y=u.Y.sum()))
            for name,keys,k in [('T',['Q3','Q4','Q5'],'M'),('X',['Q6','Q7'],'extra'),('H',['Q1','Q2'],'Y')]:
                x[seed,arm,name]=d[d.cell.isin(keys)].groupby('i')[k].mean().values*100
    rows=[]
    for label,a,b,g in [('A1','T','S','T'),('A2','I','S','X'),('A3','T','S','X'),('A4','SC','Sw','T')]+[('H_'+a,a,'H','H') for a in ['T','I','Z','S']]:
        d=np.stack([x[s,a,g]-x[s,b,g] for s in range(5116,5124)])
        assert d.shape==(8,400)
        for k,v in strata.items():
            lo,hi=crossed(d,v,91222)
            rows.append(dict(contrast=label,cluster=k,pp=d.mean(),lo=lo,hi=hi))
    for name,data in [('crossed',rows),('shown',shown),('capability',flags)]:
        pd.DataFrame(data).to_csv(W/(name+'9.csv'),index=False)
if __name__=='__main__':supplemental()
