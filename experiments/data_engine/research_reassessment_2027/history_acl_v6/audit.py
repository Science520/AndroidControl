"""Independent aggregate-only v5 audit. No new generation or changes to v5."""
from pathlib import Path
import collections as co,json,csv,hashlib
import numpy as np
from scipy.special import expit
Z=Path(__file__).resolve().parent
W=Z.parent/'history_acl_v5';Q=W/'private';B=Z.parent/'history_acl_v4/private'
def read(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,rows):
    with (Z/(name+'.csv')).open('w') as f:
        t=csv.DictWriter(f,fieldnames=rows[0]);t.writeheader();t.writerows(rows)
def fit(X,hits,n):
    # Grouped logistic regression with run fixed effects. Empty bootstrap strata have zero weight.
    k=n>0;X=X[k];hits=hits[k];n=n[k];b=np.zeros(X.shape[1])
    keep=(X!=0).any(0);d=X[:,keep]
    for j in range(50):
        p=expit(X@b)
        score=d.T@(hits-n*p)
        H=d.T@((n*p*(1-p))[:,None]*d)
        if abs(score).max()<1e-8:return b
        b[keep]+=np.linalg.solve(H,score)
    raise ArithmeticError('unconverged')
xs=read(B/'N.cases');L=np.array([len(x['history']) for x in xs]);assert len(xs)==562
rng=np.random.default_rng(27619)
def summarise(family,v,models):
    a=np.stack(v);out=[]
    for j,name in enumerate(models):
        low,high=np.quantile(a[1:,j],[.025,.975])
        out.append(dict(family=family,term=name,estimate=a[0,j],lo=low,hi=high,exp_est=np.exp(a[0,j]),exp_lo=np.exp(low),exp_hi=np.exp(high),draws=len(v)-1))
    return out
def audit(fam):
    n={'s':20,'q':10}[fam];cells=['Taa','Tak','Tka','Tkk']
    tab=np.zeros((n,4,562),int);copy=co.Counter();runs=sorted(read(Q/(fam+'.scores')))
    complete=read(Q/(fam+'.completed'))['outputs']
    assert len(runs)==n
    for j,(s,arm,path,hsh) in enumerate(runs):
        assert digest(Q/path)==hsh and s==5101+j//2 and arm==['all_four','fixed'][j%2]
        p=Path(path).parent/'outputs';assert digest(Q/p)==complete[str(p)]
        data=read(Q/path);assert len(data)==5620
        for r,line in zip(data,(Q/p).open(),strict=True):
            c=r['cell'];i=r['i']
            if c[0]!='T':continue
            mat=c[1]==c[2]
            tab[j,cells.index(c),i]=r['M']
            copy[mat,'total']+=1
            if not r['M']:continue
            raw=json.loads(line)[2];k={'a':'action','k':'kind'}[c[1]]
            hist={a['action'] for a in xs[i]['history']}
            literal=any(raw==json.dumps({k:t},separators=(',',':')) for t in hist)
            copy[mat,'omit']+=1;copy[mat,'exact']+=literal
            copy[mat,'absent']+=r['decl'] not in hist
    counts=[dict(family=fam,match=int(m),**{k:copy[m,k] for k in ('total','omit','exact','absent')}) for m in (True,False)]
    run,cell,l=np.indices((n,4,3)).reshape(3,-1)
    mt=np.isin(cell,[0,3]);ln=np.log(l+1)
    X=np.column_stack([np.eye(n)[run],cell%2,mt,ln])
    Xi=np.column_stack([X,ln*mt]);Xs=np.column_stack([X,mt*(run%2==0)])
    bins=(L[None,:]==np.arange(1,4)[:,None]).astype(float)
    def one(a,b):
        w=bins*b;hits=(tab@w.T)*a[:,None,None]
        tot=np.broadcast_to(w.sum(1)*a[:,None,None],hits.shape)
        return np.r_[fit(X,hits.ravel(),tot.ravel())[-3:],*[fit(m,hits.ravel(),tot.ravel())[-1] for m in (Xi,Xs)]]
    vals=[one(np.ones(n),np.ones(562))]
    for _ in range(2000):
        vals.append(one(np.repeat(rng.multinomial(n//2,[2/n]*(n//2)),2),rng.multinomial(562,[1/562]*562)))
    rates=[]
    for l in (1,2,3):
        a=tab[:,:,L==l].mean((0,2))
        rates.append(dict(family=fam,L=l,n=int(sum(L==l)),match=a[[0,3]].mean(),mismatch=a[[1,2]].mean()))
    print(fam,counts,vals[0])
    return counts,summarise(fam,vals,['answer_kind','match','log_length','match_by_length','match_by_schedule']),rates
def extras():
    a=read(Q/'extras.scores');groups=co.defaultdict(list)
    m=sum(v['r'] for v in read(Q/'exdev-1/launch.json')['tasks'].values());assert m==1328
    for s,arm,p,h in read(Q/'s.scores'):
        if s==5101:a.extend(dict(r,cond='L1',arm=arm) for r in read(Q/p))
    for j,r in enumerate(a):
        c=r['cell'];k=r['cond']
        if k=='novel':c=c[:2]+'e'
        groups['C' if j<m else 'N',r['arm'],k,c].append(r)
    out=[]
    for (panel,arm,k,c),g in sorted(groups.items()):
        assert len({r['i'] for r in g})==len(g)
        if k=='novel':assert len(g)==(200 if panel=='C' else 128)
        out.append(dict(panel=panel,arm=arm,condition=k,cell=c,n=len(g),**{t:sum(r[t] for r in g) for t in ['M','wrong','Y','W','I','free']}))
    write('extra_cells',out)
    steps={i:n for i,n,ok in read(Q/'prefixes') if ok}
    out=[]
    for scheme in ['as_audited','common123']:
        rows=[]
        for arm in ['fixed','all_four']:
            for k in ('T1','T2','T3','Tfull'):
                for r in groups['N',arm,k,'Taa']:
                    i=r['i']
                    if scheme=='common123' and (L[i]<3 or k=='Tfull'):continue
                    if k!='Tfull' and L[i]<int(k[1]):continue
                    rows.append([i,int(arm=='fixed'),steps[i] if k=='Tfull' else int(k[1]),r['M']])
        i,arm,l,y=np.array(rows).T;X=np.column_stack([np.ones(len(y)),arm,np.log(l)])
        assert scheme!='common123' or len(rows)==6*len(set(i))
        weights=[np.ones(128)]+list(rng.multinomial(128,[1/128]*128,2000))
        print(scheme,len(rows),len(set(i)))
        out+=summarise(scheme,[[fit(X,w[i]*y,w[i])[-1]] for w in weights],['log_length'])
    return out
def probes():
    data=co.defaultdict(list);unique={}
    for r in csv.DictReader((W/'reversals.csv').open()):
        if r['act']=='ref':continue
        k=tuple(r[t] for t in ('seed','form','act','contrast'))
        b={t:r[t] for t in ('contexts','bound_shared','outside','quote')}
        assert unique.setdefault(k,b)==b
        for label in ['all','covered']:
            if label=='covered' and float(r['outside'])>.05:continue
            data[r['seed'],'name' if r['contrast'].startswith('name') else 'order',label].append((k,r))
    write('bounds',[dict(seed=s,form=f,action=a,contrast=c,**r) for (s,f,a,c),r in unique.items()])
    write('probes',[dict(seed=s,contrast=c,coverage=l,n=sum(int(r['comparisons']) for k,r in g),strong=sum(int(r['strong']) for k,r in g),bound=sum(int(unique[k]['bound_shared']) for k in set(k for k,r in g))) for (s,c,l),g in sorted(data.items())])
if __name__=='__main__':
    probes();other=extras()
    a,b,c=zip(*map(audit,'sq'))
    write('copies',sum(a,[]));write('logit',sum(b,[])+other);write('by_length',sum(c,[]))
