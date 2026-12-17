"""Explicit paired episode resampling. The same draws serve every column within each sample."""
from protocol3 import *
import csv,io
import numpy as np
def table(name,values):
    b=io.StringIO();w=csv.DictWriter(b,list(dict.fromkeys(k for r in values for k in r)),lineterminator='\n')
    w.writeheader();w.writerows(values);put(F/name,b.getvalue(),True)
def weights(n):
    assert n>0
    g=np.random.default_rng(20261217)
    for _ in range(100):
        v=g.integers(n,size=(200,n))
        yield np.bincount((v+np.arange(len(v))[:,None]*n).ravel(),minlength=200*n).reshape(200,n)/n
def ci(a):
    a=np.asarray(a,float)
    assert a.ndim==2 and np.isfinite(a).all()
    if not len(a):return []
    y=np.vstack([w@a for w in weights(len(a))])
    assert y.shape==(20000,a.shape[1])
    return [dict(est=float(m),lo=float(l),hi=float(u),adjlo=float(al),adjhi=float(au),sd=float(s)) for m,s,(al,l,u,au) in zip(a.mean(0),a.std(0,ddof=1 if len(a)>1 else 0),np.quantile(y,[.0125,.025,.975,.9875],axis=0).T)]
def report(c,data,group='all',unit='pp'):
    names=list(data)
    mat=np.array([data[k] for k in names],float)
    assert mat.ndim==3
    n=mat.shape[1]
    if n==0:return [dict(cohort=c,group=group,metric=x,n=0,unit=unit) for x in names]
    out=[]
    for k,block,x in zip(names,mat,ci(mat.mean(2).T)):
        out.append(dict(cohort=c,group=group,metric=k,n=n,policies=mat.shape[2],unit=unit,**x,seeds=dump(block.mean(0).tolist()),positive=int((block>0).sum()),negative=int((block<0).sum()),ties=int((block==0).sum())))
    return out
def teacher_review(c):
    d=proof(c);cases=read(P/f'{c}.cases');b=read(P/f'{c}.bound')
    assert cases==sample(c) and read(P/f'{c}.req')==make(c)
    n=len(cases);z={};fxt=[];alts=[]
    for s in SEEDS:
        fxt.extend(read(d/f'{s}.fixture'))
        binding={v['id']:sha(dump(v)) for v in b}
        for r in rows(d/f'{s}.jsonl'):
            v=b[4*r['i']+['TX','TZ','HX','HZ'].index(r['a'])]
            assert v['id']==r['id'] and binding[r['id']]==r['binding'] and r['s']==s
            assert v['query'][r['r']]['tails'][r['t']]==[r['tail']]
            assert abs(r['logp']+r['den']-r['logit'])<2e-5 and r['logp']<=0 and r['reserved']<=40*2**30
            k=r['i'],s,r['a'],r['r'],r['t']
            assert k not in z
            z[k]=r
    assert len(z)==24*n*len(SEEDS) and len(fxt)==9
    data={}
    for a in ('TX','TZ','HX','HZ'):
        for role in 'pqr':
            def block(k,t):return np.array([[z[i,s,a,role,t][k] for s in SEEDS] for i in range(n)])
            l=block('logp',0)-block('logp',1)
            diff=block('logit',0)-block('logit',1)
            alt=1-np.exp(block('logp',0))-np.exp(block('logp',1))
            assert abs(l-diff).max()<1e-4 and abs(alt-block('other',0)).max()<2e-6
            data[a+role]=l
            alts.append(dict(arm=a,query=role,n=alt.size,mean=float(alt.mean()),p95=float(np.quantile(alt,.95)),maximum=float(alt.max()),close=float(np.exp(block('logp',0)).mean()),continue_mass=float(np.exp(block('logp',1)).mean()),first_div_error=float(abs(l-diff).max())))
    for h in 'TH':
        data[h+'p']=data[h+'Xp']-data[h+'Zp']
        data[h+'q']=data[h+'Zq']-data[h+'Xq']
        data[h+'S']=(data[h+'p']+data[h+'q'])/2
        data[h+'NC']=data[h+'Xr']-data[h+'Zr']
    for k in ['S','NC','p','q']:data['delta'+k]=data['T'+k]-data['H'+k]
    r=report(c,data,unit='nat')
    for name,fn in [('repeat',lambda d:d['repeat']),('unique',lambda d:not d['repeat']),('last',lambda d:d['last']),('notlast',lambda d:not d['last'])]:
        mask=np.array([fn(pick(v)) for v in cases])
        r.extend(report(c,{k:data[k][mask] for k in ('TS','HS','deltaS','TNC','HNC','deltaNC','Tp','Tq')},name,'nat'))
    for a in ['click','type','open_app','scroll','long_press']:
        mask=np.array([pick(v)['p']==a for v in cases])
        r.extend(report(c,{k:data[k][mask] for k in ('TS','HS','deltaS','TNC','HNC','deltaNC','Tp','Tq')},'recent_'+a,'nat'))
    if c=='P2':
        assert cases==read(P/'P1.cases')
        old=read(P/'P1.values')
        r.extend(report(c,{k:data[k]-old[k] for k in ('TS','HS','deltaS','TNC','HNC','deltaNC','Tp','Tq')},'space-minus-original','nat'))
    put(P/f'{c}.values',{k:v.tolist() for k,v in data.items()},True)
    table(c+'_probe.csv',r);table(c+'_mass.csv',alts)
    info=dict(n=n,fixture_pairs=len(fxt),max_logit_error=max(x['gap'] for x in fxt),max_lp_error=max(x['lp_error'] for x in fxt),padded=sum(x['pad']>0 for x in fxt),avg_other=np.mean([v['mean'] for v in alts]).item(),p95_max=max(v['p95'] for v in alts),max_first_diff=max(v['first_div_error'] for v in alts),rows=[x for x in r if x['group'] in ('all','space-minus-original') and x['metric'] in ('TS','HS','deltaS','TNC','HNC','deltaNC','Tp','Tq')])
    assert info['padded']>0
    put(F/f'{c}_review.json',info,True);log('verified',c,n,info['avg_other'])
if __name__=='__main__':teacher_review(sys.argv[1])
