"""Process bivariate outputs at the declared full denominator, never condition on stability."""
from common4 import *
import csv,itertools,math,numpy as np
from scipy import stats as st
def save(name,rs):
    with (W/(name+'.csv')).open('w') as f:
        w=csv.DictWriter(f,fieldnames=rs[0].keys(),lineterminator='\n')
        w.writeheader();w.writerows(rs)
def vectors(rs):
    cells=[c[:3] for c in matrix()]
    n=len(rs)//10
    assert len(rs)==10*n and all(x['i']==i//10 and x['cell']==cells[i%10] for i,x in enumerate(rs))
    d={c:rs[j::10] for j,c in enumerate(cells)}
    def vec(c,key):return np.array([r[key] for r in d[c]],dtype=int)
    contrast={};switch=[]
    for z in 'HT':
        part=[];whole=[]
        for o,p in [('a','k'),('k','a')]:
            u=z+o+o;v=z+p+o
            same=np.array([a['decl']==b['decl']!='-' for a,b in zip(d[u],d[v])])
            delta=vec(u,'M')-vec(v,'M')
            whole.append(delta);part.append(same*delta)
            contrast[z+o]=delta
            for direction,k in [(1,v),(-1,u)]:
                a=delta==direction
                switch.append(dict(form=z,answer=o,missing_on='matched' if direction==1 else 'mismatched',denominator=n,flips=sum(a),same=sum(a&same),same_Y=sum(a*same*vec(k,'Y')),same_W=sum(a*same*vec(k,'W'))))
        contrast[z+'diag']=np.mean(whole,axis=0);contrast[z+'stable']=np.mean(part,axis=0)
    for z in 'DHT':
        for key in ['M','I','W','Y','free','wrong','A']:
            contrast[z+'_'+key]=np.mean([vec(c,key) for c in cells if c[0]==z],axis=0)
        assert np.allclose(sum(contrast[z+'_'+j] for j in 'IWY'),1.)
    contrast['K']=contrast['Tdiag']-contrast['Hdiag']
    contrast['K_same']=contrast['Tstable']-contrast['Hstable']
    contrast['K_rest']=contrast['K']-contrast['K_same']
    beta=sum((1 if c[0]=='T' else -1)*(1 if c[1]==c[2] else -1)*vec(c,'M') for c in cells if c[0]!='D')/8
    assert np.array_equal(4*beta,contrast['K'])
    return contrast,switch
def bounds(v):
    return np.quantile(v,[.025,.975]).tolist()
def infer(z,nboot=20000):
    rng=np.random.default_rng(518895)
    ns,nt=z.shape
    z=z*100
    s=z.mean(1);mu=s.mean()
    loo=(s.sum()-s)/(ns-1)
    sd=s.std(ddof=1)
    p=st.ttest_1samp(s,0).pvalue if sd else float(mu==0)
    half=st.t.ppf(.975,ns-1)*sd/np.sqrt(ns)
    exact=np.mean([abs(np.dot(sign,s))>=abs(s.sum())-1e-9 for sign in itertools.product([-1,1],repeat=ns)])
    ts=[];cross=[];ss=[]
    for _ in range(nboot//250):
        w=rng.multinomial(nt,np.full(nt,1/nt),250)/nt
        b=rng.multinomial(ns,np.full(ns,1/ns),250)/ns
        h=w@z.T
        ts.extend(h.mean(1));cross.extend((b*h).sum(1));ss.extend(b@s)
    return dict(pp=mu,seed_sd=sd,t_lo=mu-half,t_hi=mu+half,t_p=p,sign_flip_p=exact,loo_min=loo.min(),loo_max=loo.max(),**{j+'_'+k:v for j,values in [('task',ts),('seed',ss),('cross',cross)] for k,v in zip(['lo','hi'],bounds(values))})
def analyze(which):
    points={};flips=[];rates=[];table=[];overall=[]
    for s,c,f,h in read(Q/f'{which}.scores'):
        assert digest(Q/f)==h
        rows=read(Q/f)
        measures,sw=vectors(rows)
        flips.extend(dict(seed=s,arm=c,**t) for t in sw)
        points[s,c]=measures
        for cell in matrix():
            r=[t for t in rows if t['cell']==cell[:3]]
            rates.append(dict(seed=s,arm=c,cell=cell[:3],n=len(r),**{k:sum(t[k] for t in r) for k in ('M','wrong','free','Y','W','I','A','V','Y10','Y20')}))
    seeds=sorted({s for s,_ in points})
    for k in measures:
        f,a=[np.stack([points[s,c][k] for s in seeds]) for c in ('fixed','all_four')]
        for j,(x,y) in enumerate(zip(f,a)):
            table.append(dict(seed=seeds[j],measure=k,fixed=100*x.mean(),all_four=100*y.mean(),delta=100*(y-x).mean(),leave_out=100*np.delete(a-f,j,axis=0).mean()))
        if k in ['K','K_same','K_rest','T_M','T_Y','T_I','T_W','H_Y','D_Y','Ta','Tk','Ha','Hk','T_wrong','T_free']:
            for c,z in [('fixed',f),('all_four',a),('delta',a-f)]:
                overall.append(dict(measure=k,arm=c,**infer(z)))
    for name,data in [('seed',table),('flips',flips),('rates',rates),('estimates',overall)]:save(which+'_'+name,data)
    return {x['measure']:x for x in overall if x['arm']=='delta'}
def family(models):
    p=analyze('s')
    print('PRIMARY',p['K_same'])
    tests=[dict(base='s',test=k,p=p[k]['t_p']) for k in ['K','T_M','T_Y']]
    if models:
        rep=analyze(models[0])
        tests.append(dict(base=models[0],test='K_same',p=rep['K_same']['t_p']))
    else:tests.append(dict(base='unavailable',test='K_same',p=1.))
    prev=0
    for i,r in enumerate(sorted(tests,key=lambda t:t['p'])):
        prev=max(prev,min(1.,r['p']*(4-i)));r['holm']=prev
    save('secondary',tests)
if __name__=='__main__':family(sys.argv[1:])
