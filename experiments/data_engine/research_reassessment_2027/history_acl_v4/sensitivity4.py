"""Post hoc paired wording contrast and independent resampling checks, no new generation."""
from common4 import *
from estimates import *
from score4 import records4
def run():
    m=read(Q/'complete.json')
    hist=[];effects={};jobs=[]
    for code in ['Nb','Np','Eb']:
        n=562 if code!='Eb' else 490
        data=m['sets'][code]
        for c,fs in data.items():
            for s,f in enumerate(fs):
                a=read(Q/f)
                assert all(r['i']==i//10 and r['cell']==CELLS[i%10]+code[1] for i,r in enumerate(a))
                if c=='25' and s==0:first=np.array([x['ref'] for x in a])
                assert np.array_equal(first,[x['ref'] for x in a])
        x=np.array([[[r['M'] for r in read(Q/f)] for f in data[c]] for c in ['25','50','75']]).reshape(3,3,n,10)
        weights=np.array([0,0,-1,1,1,-1,1,-1,-1,1])
        twice=x@weights
        for metric,z in [('theta',twice[2]-twice[0]),('50.K',twice[1])]:
            effects[code+metric]=z.T/2
            # Summed two-times effects, no episode identifiers.
            for value,count in sorted(collections.Counter(z.sum(0)).items()):hist.append(dict(dataset=code,metric=metric,sixfold=int(value),frequency=count))
        print(code,'rows with argument targets',sum(i not in ['back','home','wait'] for i in first[::10]))
    write(W/'boot_support.csv',hist)
    extras=intervals({k+' paraphrase minus trained':effects['Np'+k]-effects['Nb'+k] for k in ('theta','50.K')})
    write(W/'posthoc_wording.csv',extras)
    for j,s in enumerate([4101,4102,4103]):
        init=set()
        for i,c in enumerate([25,50,75]):
            gpu=(i+j)%3
            d=Q/f'fit{j}-1'/f'acl4_fit{j}_1_{gpu}'
            init.add(read(d/'fit.json')['init'])
            seq=list(records4(d/'exposures'))
            pairs=collections.defaultdict(list)
            for step,idx,k,a,b,pixels,na,nb in seq:pairs[idx].append(k)
            assert len(seq)==7998 and len(pairs)==3999 and all(len(v)==2 and v[0][1]!=v[1][1] for v in pairs.values())
            fixed=[(step,idx,b,pixels,na,nb) for step,idx,k,a,b,pixels,na,nb in seq]
            if i==0:reference=fixed
            assert fixed==reference
            jobs.append(dict(seed=s,c=c,card=gpu,steps=seq[-1][0],rows=len(seq),target_order=sha(dump(fixed)),init=read(d/'fit.json')['init']))
        assert len(init)==1
    write(W/'fit_proof.csv',jobs)
    print('matched schedule and checkpoint proof',len(jobs))
if __name__=='__main__':run()
