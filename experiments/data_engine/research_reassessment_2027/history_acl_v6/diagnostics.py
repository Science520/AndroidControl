from audit import *
from scipy.stats import t
def supplement():
    out=[];counts=[];pool=[];records=[]
    for f in 'sq':
        for s,arm,file,h in read(Q/(f+'.scores')):
            p=Q/file
            r=read(p)
            lookup={(d['i'],d['cell']):d for d in r}
            assert len(lookup)==5620
            odds=[]
            for k,b in [('a','k'),('k','a')]:
                def odds0(h):
                    m=sum(lookup[i,'T'+h+k]['M'] for i in range(562))
                    return np.log((m+.5)/(562-m+.5))
                odds.append(odds0(k)-odds0(b))
            records.append([f,s,arm,np.mean(odds)])
            for form in 'DHT':
                g=[d for d in r if d['cell'][0]==form]
                pool.append(dict(family=f,seed=s,arm=arm,form=form,n=len(g),**{k:sum(d[k] for d in g) for k in ['M','wrong','I','W','Y']}))
            if s!=5101 or f!='s':continue
            base=read(B/'Nb');other=read(Q/'additional')
            original={(v['i'],v['text']):json.loads(l)[1] for v,l in zip(base,(p.parent/'outputs').open(),strict=True)}
            root=Q/'excontrol-1'
            j,=[k for k,u in read(root/'launch.json')['tasks'].items() if u['c']==arm]
            repeat=[];diff=set()
            for x,l in zip(other,(root/j/'outputs').open(),strict=True):
                key=x['i'],x['text']
                if key not in original:continue
                same=original[key]==json.loads(l)[1]
                repeat.append((x['cond'],int(not same)))
                if not same:diff.add(key)
            out.append(dict(arm=arm,compared=len(repeat),changed=sum(v for _,v in repeat),distinct_changed=len(diff)))
            counts.append(dict(arm=arm,**{k:sum(lookup[i,'Taa'][k] for i in range(128)) for k in ['M','Y','W','wrong','I']}))
        tab={(s,a):o for fam,s,a,o in records if fam==f}
        x=np.array([tab[s,'all_four']-tab[s,'fixed'] for s,a in tab if a=='fixed'])
        print(f,'seed mean log OR diff',x.mean(),t.interval(.95,len(x)-1,loc=x.mean(),scale=x.std(ddof=1)/np.sqrt(len(x))))
    print(out,counts)
    write('batch',out);write('baseline128',counts)
    totals=[]
    for f in 'sq':
        for z in 'DHT':
            row=dict(family=f,form=z,**{k:sum(u[k] for u in pool if u['family']==f and u['form']==z) for k in ['n','M','wrong','I','W','Y']})
            print(row);totals.append(row)
    write('observed',totals)
if __name__=='__main__':supplement();probes()
