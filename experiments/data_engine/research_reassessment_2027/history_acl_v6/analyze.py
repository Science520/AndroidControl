"""Fixed-family inference for the three follow-up studies."""
from common4 import *
import numpy as np,csv,itertools
from scipy import stats
def save(name,rows):
    with (W/(name+'.csv')).open('w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def interval(x):
    d=x.mean(1)*100;se=stats.sem(d)
    delta=stats.t.ppf(.975,len(d)-1)*se
    n,m=x.shape;rg=np.random.default_rng(62020)
    v=rg.multinomial(n,[1/n]*n,5000)/n@x
    b=(v*rg.multinomial(m,[1/m]*m,5000)).mean(1)*100
    lo,hi=np.quantile(b,[.025,.975])
    flips=np.array(list(itertools.product([-1,1],repeat=n)))@d/n
    p=2*stats.t.sf(abs(d.mean())/se,n-1) if se else float(d.mean()==0)
    return dict(seeds=n,screens=m,pp=d.mean(),lo=d.mean()-delta,hi=d.mean()+delta,p=p,sign=np.mean(abs(flips)>=abs(d.mean())-1e-10),cross_lo=lo,cross_hi=hi)
outcomes=('M','wrong','I','W','Y','free')
def collect():
    data={};rates=[];gates=[];init=collections.defaultdict(set)
    for path in sorted(Q.glob('*-1/launch.json')):
        d=path.parent
        assert read(d/'audit.json')['verified'] and read(d/'audit.json')['success']
        for j,t in read(path)['tasks'].items():
            seed,arm=t['seed'],t['c'];suite=Path(t['inference']).name
            if t['n']:init[seed].add(read(d/j/'fit.json')['init'])
            rec=read(d/j/'scores');assert len(rec)==t['r']
            cells=collections.defaultdict(list)
            for r in rec:cells[r['panel'],r['cell']].append(r)
            key=(suite,seed,arm)
            assert key not in data
            data[key]={}
            for (panel,c),rs in cells.items():
                n=len(rs);assert [r['i'] for r in rs]==list(range(n))
                assert n==dict(dev=200,N=562,R=277)[panel]
                rates.append(dict(suite=suite,seed=seed,arm=arm,panel=panel,cell=c,n=n,**{k:sum(r[k] for r in rs) for k in outcomes}))
                if panel!='dev':
                    data[key][c]={k:np.array([r[k] for r in rs]) for k in outcomes+('decl',)}
            if suite!='replica':
                for z in 'DH':
                    g=[r for r in rec if r['panel']=='dev' and r['cell'][0]==z]
                    n=len(g);click=[r for r in g if r['click']]
                    assert n==(200 if z=='D' else 400) and len(click)==.725*n
                    v=n-sum(r['I'] for r in g);y=sum(r['Y'] for r in g);yc=sum(r['Y'] for r in click)
                    gates.append(dict(suite=suite,seed=seed,arm=arm,form=z,n=n,valid=v,agree=y,click=yc,passed=v>=.95*n and y/n>=(.475 if z=='D' else .546666) and yc>=.3*len(click)))
    assert len(init)==5 and all(len(v)==1 for v in init.values()) and len(data)==55 and len(gates)==70
    save('rates',rates);save('gates',gates)
    return data,{s:all(g['passed'] for g in gates if g['suite']==s) for s in ('event','transfer')}
def contrasts(data):
    rows=[];primary=[]
    def add(suite,contrast,key,x,test=False):
        row=dict(suite=suite,contrast=contrast,outcome=key,**interval(np.stack(x)),holm='')
        if test:primary.append(row)
        rows.append(row)
    for k in outcomes:
        for suite in ('event','replica'):
            def diff(seed,c,z,same=False):
                u=data[suite,seed,c]
                pairs=[('e','a'),('e','k')] if suite=='event' else [('a','k'),('k','a')]
                vals=[]
                for o,h in pairs:
                    a,b=u[z+o+o+'b'],u[z+h+o+'b']
                    vals.append((a[k]-b[k])*(((a['decl']==b['decl'])&(a['decl']!='-')) if same else 1))
                return np.mean(vals,axis=0)
            for same in ([False,True] if k=='M' else [False]):
                def armvec(c,z):
                    return np.stack([diff(s,c,z,same) for s in range(5101,5111)])
                vec={z:(armvec('fixed',z)+armvec('all_four',z))/2 for z in 'HT'}
                for label,x in [('T',vec['T']),('H',vec['H']),('K',vec['T']-vec['H'])]:
                    add(suite,label+('_same' if same else ''),k,x,not same and k in ('M','wrong') and label==('T' if suite=='event' else 'K'))
        for fmt,keys in [('event',[h+'eb' for h in 'ake']),('prose',[h+o+'p' for h in 'ak' for o in 'ak']),('json',[h+o+'b' for h in 'ak' for o in 'ak'])]:
            for z in 'TH':
                def v(arm):
                    return np.stack([np.mean([data['transfer',s,arm][z+c][k] for c in keys],0) for s in range(5101,5106)])
                for a,b in [('match','complete'),('mismatch','complete'),('match','mismatch')]:
                    add('transfer','_'.join([z,fmt,a,b]),k,v(a)-v(b),z=='T' and b=='complete' and k in ('M','wrong') and fmt!='json')
    assert len(primary)==12
    mx=0
    for i,r in enumerate(sorted(primary,key=lambda r:r['p'])):
        mx=max(mx,min(1.,r['p']*(len(primary)-i)));r['holm']=mx
    return rows,primary
def runall():
    data,gates=collect();results,tests=contrasts(data)
    save('contrasts',results);save('primary',tests)
    guard={}
    for t in tests:
        if t['suite']=='transfer' and t['outcome']=='M':
            c=t['contrast'];g={r['outcome']:r for r in results if r['contrast']==c}
            guard[c]=bool((gates['transfer'] or 'prose' in c) and t['holm']<.05 and t['pp']<0 and g['wrong']['hi']<=2 and g['I']['hi']<=2 and g['Y']['lo']>=-2)
    put(W/'decision.json',dict(event_gate=gates,beneficial=guard))
if __name__=='__main__':runall()
