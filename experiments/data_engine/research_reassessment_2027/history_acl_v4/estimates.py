"""Episode tensors use the axes (episode, matched seed, coupling, cell)."""
import numpy as np,csv
CELLS=['D-a','D-k','Haa','Hak','Hka','Hkk','Taa','Tak','Tka','Tkk']
def contrasts(x):
    assert x.shape[1:]==(3,3,10) and np.isfinite(x).all()
    out={}
    for j,c in enumerate((25,50,75)):
        a=x[:,:,j,:].astype(float)
        for t,z in [(2,'H'),(6,'T')]:
            aa,ak,ka,kk=np.moveaxis(a[:,:,t:t+4],2,0)
            out[f'{c}.{z}.a']=aa-ka
            out[f'{c}.{z}.k']=kk-ak
            out[f'{c}.{z}.diag']=(aa-ka+kk-ak)/2
            out[f'{c}.{z}.lex']=(aa+ak-ka-kk)/2
            out[f'{c}.{z}.avg']=(aa+ak+ka+kk)/4
            for i in range(t,t+4):out[f'{c}.{CELLS[i]}-D']=a[:,:,i]-a[:,:,(i%2)]
        for i in range(2,6):out[f'{c}.detail.{CELLS[i][1:]}']=a[:,:,i]-a[:,:,i+4]
        out[f'{c}.detail.avg']=(a[:,:,2:6]-a[:,:,6:]).mean(2)
        out[f'{c}.K']=out[f'{c}.T.diag']-out[f'{c}.H.diag']
    out['theta']=out['75.K']-out['25.K']
    return out
def intervals(d,groups=None):
    labels=list(d);n=len(d[labels[0]])
    a=np.stack([d[k] for k in labels],axis=-1)*100.
    assert a.shape[:2]==(n,3) and np.isfinite(a).all()
    u=a.mean(1)
    if groups is None:groups=list(range(n))
    _,inv=np.unique(groups,return_inverse=True)
    size=np.bincount(inv);b=len(size)
    assert b>=2
    sums=np.zeros((b,len(labels)));np.add.at(sums,inv,u)
    rng=np.random.default_rng(41717)
    r=[]
    for _ in range(40):
        weights=rng.multinomial(b,np.ones(b)/b,500).astype(float)
        r.append((weights@sums)/(weights@size)[:,None])
    bounds=np.quantile(np.concatenate(r),[.025,.975,.0125,.9875],axis=0)
    return [dict(metric=k,n=n,blocks=b,est=u[:,j].mean(),lo=l,hi=h,adjlo=al,adjhi=ah,**{f's{i}':v for i,v in enumerate(a[:,:,j].mean(0))},**{f'loo{i}':np.delete(a[:,:,j],i,1).mean() for i in range(3)}) for j,(k,(l,h,al,ah)) in enumerate(zip(labels,bounds.T))]
def write(p,rows):
    with open(p,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
