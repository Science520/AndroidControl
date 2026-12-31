"""Linear contrasts over arm by condition means. Coefficients multiply percentage points."""
from formats import P2,P3
import numpy as np
from itertools import product
from scipy.stats import t
DRAWS=10000
BASE_SEED=231231
MODELS=['q','g','e','t']
def family(m,p,e):
    if p=='B' and m=='q' and e in ('L_S','L_gap','K_S','K_gap'):return 'external'
    if p=='A' and m!='q' and e in ('L_gap','K_gap'):return 'architectures'
    if m=='q' and e in ('C_S','B'):return 'schema'
    return ''
def tests():
    return [(m,p,e) for m in MODELS for p in 'AB' for e in ('L_S','L_gap','K_S','K_gap','C_S','B') if family(m,p,e)]
def formulas(block):
    if block==2:
        for name,metric,x,y,pop in [('L','M','TJ','TP','tap'),('K','E','IN','OUT','all')]:
            for a in 'SZ':yield name+'_'+a,metric,pop,{(a,x):1,(a,y):-1}
            yield name+'_gap',metric,pop,{('S',x):1,('S',y):-1,('Z',x):-1,('Z',y):1}
        for x,y in [('IN','OUT'),('TJ','TP')]:
            yield 'Z'+x+'-S'+y,'Y','tap' if x=='TJ' else 'all',{('Z',x):1,('S',y):-1}
        return
    weights=dict(d_O=[1,-1,0,0],d_N=[0,0,-1,1],C=[.5,-.5,-.5,.5],D=[1,-1,-1,1],
                 output_main=[-.5,-.5,.5,.5],history_main=[-.5,.5,-.5,.5],no_log_penalty=[0,0,0,0,1,-1])
    for k,w in weights.items():
        for a in 'SZ':yield k+'_'+a,'Y','all',{(a,h):c for c,h in zip(w,P3) if c}
    yield 'B','Y','all',{(a,h):v*c for a,v in zip('SZ',[1,-1]) for c,h in zip(weights['C'],P3)}
def comparisons(block):
    hs=P2 if block==2 else P3
    for h in hs:yield ('Z',h),('S',h)
    for a in 'SZ':
        for x,y in ([('TJ','TP'),('IN','OUT'),('Q4','TJ')]+[(h,'R') for h in hs[1:]] if block==2 else [('OO','NO'),('NN','ON'),('ON','OO'),('NN','NO'),('empty-O','empty-N'),('OO','empty-O'),('NN','empty-N')]):
            yield (a,x),(a,y)
    if block==2:
        for x,y in [('IN','OUT'),('TJ','TP')]:yield ('Z',x),('S',y)
def stats(x):
    x=np.asarray(x,float)
    k=len(x);v=x.mean();se=x.std(ddof=1)/np.sqrt(k)
    flat=np.ptp(x)<1e-11
    h=0 if flat else t.ppf(.975,k-1)*se
    p=1 if flat else t.sf(abs(v/se),k-1)*2
    flip=np.mean(np.abs(np.array(list(product([-1,1],repeat=k)))@x/k)>=abs(v)-1e-10)
    return dict(pp=v,lo=v-h,hi=v+h,p=p,constant=int(flat),df=k-1,positive=int(sum(x>1e-10)),negative=int(sum(x< -1e-10)),flip=flip,
                loo_min=(x.sum()-x.max())/(k-1),loo_max=(x.sum()-x.min())/(k-1))
def holm(values):
    p=np.asarray(values);idx=np.argsort(p);z=np.ones(len(p))
    z[idx]=np.minimum(1,np.maximum.accumulate(p[idx]*np.arange(len(p),0,-1)))
    return z
def weights(p,m,groups,taps,subset,cluster=False):
    # Same episode RNG for all models. A template receives one weight across strata.
    n=8 if m=='q' else 6
    rng=np.random.default_rng(BASE_SEED+MODELS.index(m)+10*int(p=='B'))
    sw=rng.multinomial(n,np.full(n,1/n),size=DRAWS)/n
    ew=np.zeros((DRAWS,len(groups)),float)
    if cluster:
        g,ix=np.unique(groups,return_inverse=True)
        u=np.random.default_rng(BASE_SEED+400+int(p=='B'))
        w=u.multinomial(len(g),np.full(len(g),1/len(g)),size=DRAWS)[:,ix]
    for k in (0,1):
        ids=np.where(np.asarray(taps)==k)[0]
        if not len(ids):continue
        if cluster:
            a=w[:,ids].copy()
            a[a.sum(axis=1)==0]=1
            ew[:,ids]=a/a.sum(axis=1)[:,None]*len(ids)
        else:
            rng=np.random.default_rng(BASE_SEED+100+2*int(p=='B')+k)
            ew[:,ids]=rng.multinomial(len(ids),np.full(len(ids),1/len(ids)),size=DRAWS)
    return sw,ew[:,subset]/len(subset)
