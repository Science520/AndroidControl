"""Independent NumPy check of the primary bootstrap. Export only multiplicities of sample sums."""
from inference import *
def compute():
    counter=collections.Counter()
    for c in 'CEOG':
        n=len(read(V2/'private/C.cases' if c=='C' else P/f'{cohort(c)}.cases'));m=len(policies(c))
        metrics=read(P/f'{c}.metrics')
        scores={(r['a'],r['s'],r['i']):r['Y'] for r in metrics}
        pairs=np.array([[sum(scores[a,s,i]-scores['D',s,i] for s in policies(c)) for a in ('T','T_kind')] for i in range(n)],np.int16)
        rng=np.random.default_rng(20261217)
        samples=np.concatenate([pairs[rng.integers(n,size=(500,n))].sum(axis=1) for j in range(40)],axis=0)
        assert samples.shape==(20000,2)
        view={r['metric']:r for r in csv.DictReader((F/f'{c}_effects.csv').open()) if r['group']=='all'}
        for name,col in zip(['Y_T-D','Y_T_kind-D','Y_T_kind-T'],[samples[:,0],samples[:,1],samples[:,1]-samples[:,0]]):
            for k,t in zip(['adjlo','lo','hi','adjhi'],np.percentile(col*100/(n*m),[1.25,2.5,97.5,98.75])):
                assert abs(float(view[name][k])-t)<1e-8
        counter.update((c,n*m,int(a),int(b)) for a,b in samples)
        log(c,'PASS direct paired index equality at four quantiles for each of three contrasts')
    table('ablation_bootstrap.csv',[dict(cohort=c,denominator=n,action_sum=x,kind_sum=y,multiplicity=v) for (c,n,x,y),v in sorted(counter.items())])
if __name__=='__main__':compute()
