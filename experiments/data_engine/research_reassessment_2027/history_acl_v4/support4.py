from common4 import *
from estimates import *
from analyze4 import by_id
def main():
    manifest=read(Q/'complete.json');boot=[];proof=[]
    for f in ['Nb','Np','Eb']:
        n=490 if f=='Eb' else 562
        z={}
        for c,files in manifest['sets'][f].items():
            a=[]
            for file in files:
                assert digest(Q/file)==manifest['metrics'][file]
                m=by_id(read(Q/file))
                v=np.array([sum((1 if h==o else -1)*(1 if t=='T' else -1)*m[i,t+h+o+f[1]]['M'] for h in 'ak' for o in 'ak' for t in 'TH') for i in range(n)])
                a.append(v)
            z[c]=np.stack(a).sum(0)
        rng=np.random.default_rng(41717)
        w=np.concatenate([rng.multinomial(n,np.ones(n)/n,500) for _ in range(40)])
        for label,v in [('theta',z['75']-z['25']),('50.K',z['50'])]:
            sums=w@v
            for x,y in sorted(collections.Counter(sums).items()):boot.append(dict(dataset=f,metric=label,total=x,multiplicity=y))
            r,=[r for r in csv.DictReader((W/(f+'_effects.csv')).open()) if r['endpoint']=='M' and r['metric']==label]
            inp=np.array([float(r[k]) for k in ['lo','hi','adjlo','adjhi']])
            assert np.allclose(np.quantile(sums*100./(6*n),[.025,.975,.0125,.9875]),inp)
            b=np.random.default_rng(41819)
            direct=np.concatenate([v[b.integers(n,size=(500,n))].sum(1) for _ in range(40)])
            diff=np.quantile(direct*100./(6*n),[.025,.975,.0125,.9875])-inp
            assert abs(diff).max()<.2
            proof.append(dict(dataset=f,metric=label,independent_max_endpoint_gap=abs(diff).max()))
        print('bootstrap checked',f,n)
    write(W/'boot_draws.csv',boot);write(W/'recheck.csv',proof)
if __name__=='__main__':main()
