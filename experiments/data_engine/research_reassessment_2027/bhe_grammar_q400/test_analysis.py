from analyze import *
def test():
    for name,(sf,sg,zf,zg),expected in [
        ('null',(120,120,120,120),(0,0)),
        ('additive',(100,110,115,125),(3.75,0)),
        ('attenuation',(100,140,130,150),(2.5,-5)),
        ('crossover',(100,130,120,110),(-5,-10))]:
        cells=[];trials=[]
        for s in SEEDS:
            for c in CEL:
                for (a,m),k in zip(CONDITIONS,[sf,sg,zf,zg]):
                    base=dict(seed=s,arm=a,mode=m,cell=c)
                    z=dict.fromkeys(METRICS,0);z.update(Y=k,filtered=k,valid=400,W=400-k,A=k)
                    cells.append(dict(base,**z,n=400))
                    trials.extend(dict(base,i=i,Y=int(i<k)) for i in range(400))
        tab=tabulate(pd.DataFrame(cells))
        independent(trials,tab)
        f=pd.read_csv(io.StringIO(tab['focal.csv']))
        assert np.allclose(f['mean'],list(expected)*2) and f.degenerate.all()
        assert np.allclose(f.p,(f['mean']==0).astype(float)) and np.allclose(f.sign_flip_p,np.where(f['mean']==0,1,2/256))
        log('verified',name)
    a=np.arange(1,9)
    z=stats(a,100,True)
    tt=ttest_1samp(a,0)
    assert np.allclose([z['lo'],z['hi']],tt.confidence_interval()) and np.isclose(tt.pvalue,z['p'])
    assert z['loo_min']==4 and z['loo_max']==5
    stack=np.array([np.full((8,400),x) for x in [0,-5,2.5,10]])
    assert np.allclose(resample(stack),[0,-5,2.5,10])
    a=np.arange(3200).reshape(8,400)
    vals=resample(np.stack([a,a*2,-a]),1000)
    assert np.allclose(vals[:,0]*2,vals[:,1]) and np.allclose(vals[:,0],-vals[:,2])
    assert 200<np.std(vals[:,0])<450
    for bad in [cells[:-1],cells+[cells[-1]],cells[:-1]+[dict(cells[-1],n=399)]]:
        try:tabulate(pd.DataFrame(bad))
        except AssertionError:continue
        raise ValueError('bad denominator accepted')
    log('PASS denominator rejection, variance, sign symmetry, common crossed weights')
if __name__=='__main__':test()
