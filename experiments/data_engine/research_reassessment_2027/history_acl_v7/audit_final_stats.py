"""Run without arguments on tracked aggregates. --private adds paired transitions and R sensitivity checks."""
from collections import Counter,defaultdict
from pathlib import Path
import csv,itertools,json,sys
import numpy as np
from scipy import stats

HERE=Path(__file__).resolve().parent
Z=HERE.parent/'history_acl_v6'
Q=Z/'private'
arms=['fixed','all_four']
children=['match','mismatch']
def read(path):return json.loads(path.read_bytes())
def rows(name):
    with (Z/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def save(name,values):
    dest=HERE/'private/offline_audit'
    dest.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (dest/(name+'.csv')).open('w') as f:
        w=csv.DictWriter(f,fieldnames=values[0],lineterminator='\n')
        w.writeheader();w.writerows(values)

def public():
    assert __debug__
    a=rows('rates')
    assert sum(int(x['n']) for x in a)==329300
    rates={}
    for x in a:
        n=int(x['n'])
        assert n==sum(int(x[k]) for k in 'IWY') and int(x['wrong'])+int(x['M'])<=int(x['I'])
        if x['panel']=='dev':continue
        key=x['suite'],int(x['seed']),x['arm'],x['cell']
        assert key not in rates
        rates[key]={k:100*int(x[k])/n for k in ('M','wrong','I','Y','W','free')}
    def estimate(u,name,k,s):
        def r(a,c):return rates[u,s,a,c][k]
        if u=='event':
            return sum(2*r(a,'Teeb')-r(a,'Taeb')-r(a,'Tkeb') for a in arms)/4
        if u=='replica':
            return sum((1 if f=='T' else -1)*(1 if h==o else -1)*r(a,f+h+o+'b')
                       for f,h,o,a in itertools.product('HT','ak','ak',arms))/4
        z,fmt,child,control=name.split('_')
        cells=['aeb','keb','eeb'] if fmt=='event' else ['aap','akp','kap','kkp']
        return np.mean([r(child,z+c)-r(control,z+c) for c in cells])
    def alltests(u,name,k):
        seeds=list(range(5101,5106 if u=='transfer' else 5111))
        v=np.array([estimate(u,name,k,s) for s in seeds]);n=len(v)
        signs=np.array(list(itertools.product([1,-1],repeat=n)))
        flips=np.mean(np.abs(signs@v)>=abs(v.sum())-1e-9)
        if v.std()>1e-12:
            test=stats.ttest_1samp(v,0);lo,hi=test.confidence_interval();p=test.pvalue
        else:lo=hi=v.mean();p=float(abs(lo)<1e-12)
        return dict(pp=v.mean(),lo=lo,hi=hi,p=p,sign=flips),v
    gates=rows('gates')
    assert len(gates)==70
    for g in gates:
        n=int(g['n'])
        ok=(int(g['valid'])>=.95*n and int(g['click'])>=.30*.725*n and int(g['agree'])>=(95 if n==200 else 219))
        assert str(ok)==g['passed']
    passed={u:all(g['passed']=='True' for g in gates if g['suite']==u) for u in ('transfer','event')}
    tests=rows('primary');assert len(tests)==12
    target=[('event','T'),('replica','K')]+[('transfer',f'T_{fmt}_{c}_complete') for fmt in ['prose','event'] for c in children]
    assert {(r['suite'],r['contrast'],r['outcome']) for r in tests}=={(*t,k) for t in target for k in ('M','wrong')}
    ps=[];details=[];vectors=[]
    for t in tests:
        labels={k:t[k] for k in ('suite','contrast','outcome')}
        a,v=alltests(*labels.values());ps.append(a['p']);vectors.append(v)
        assert all(abs(float(t[k])-b)<1e-8 for k,b in a.items()),labels
        for i,val in enumerate(v):
            details.append(dict(**labels,seed=5101+i,pp=round(val,6),leave_one_out=round(np.delete(v,i).mean(),6)))
    order=np.argsort(ps)
    holm=np.minimum(1,np.maximum.accumulate(np.array(ps)[order]*np.arange(12,0,-1)))
    assert np.allclose(holm,[float(tests[i]['holm']) for i in order],atol=1e-10,rtol=0)
    guard={}
    for i,t in enumerate(tests):
        if t['suite']=='transfer' and t['outcome']=='M':
            name=t['contrast']
            chk={k:alltests('transfer',name,k)[0] for k in ('I','Y','wrong')}
            guard[name]=bool((passed['transfer'] or 'prose' in name) and float(t['holm'])<.05 and vectors[i].mean()<0
                             and chk['I']['hi']<=2 and chk['wrong']['hi']<=2 and chk['Y']['lo']>=-2)
    assert read(Z/'decision.json')==dict(beneficial=guard,event_gate=passed)
    save('audit_seeds',details)
    print('PASS: 12 estimates, t intervals, raw and Holm p, exact sign flips, gates and decisions')

def private():
    pair=defaultdict(dict);rep=defaultdict(list)
    for path in sorted(Q.glob('*-1/launch.json')):
        for j,t in read(path)['tasks'].items():
            suite=Path(t['inference']).name;s=t['seed']
            if suite=='event':continue
            rs=read(path.parent/j/'scores')
            if suite=='transfer':
                pair[s][t['c']]={(x['i'],x['cell']):x for x in rs if x['panel']=='N' and x['cell'][0]=='T'}
            else:
                v=np.zeros(277)
                for x in rs:
                    f,h,o,_=x['cell']
                    if f!='D':v[x['i']]+=50*x['M']*(1 if h==o else -1)*(1 if f=='T' else -1)
                rep[s].append(v)
    flow=defaultdict(Counter)
    for s,d in pair.items():
        for key,r in d['complete'].items():
            if not r['M']:continue
            c=r['cell'];fmt='event' if c[2]=='e' else 'prose' if c[3]=='p' else 'json'
            for child in children:
                v=d[child][key];u=flow[fmt,child]
                u['total']+=1
                for k in ('M','wrong','I','Y','W','free'):u[k]+=v[k]
                u['same_type']+=int(v['decl']==r['decl'])
    save('audit_transitions',[dict(format=k,arm=c,**g) for (k,c),g in sorted(flow.items())])
    v=np.array([np.mean(rep[s],axis=0) for s in sorted(rep)])
    assert v.shape==(10,277) and abs(v.mean()-float(next(r['pp'] for r in rows('primary') if r['suite']=='replica' and r['outcome']=='M')))<1e-9
    print('R',v.mean())
    lengths=np.array([len(x['history']) for x in read(Q/'R.cases')])
    print('R weighted to N length mix',np.average([v[:,lengths==j].mean() for j in (1,2,3)],weights=[57,61,444]))
    rng=np.random.default_rng(7285)
    for i in (0,1):
        ids=[json.dumps(g[i]) for g in read(Q/'R.groups')]
        unique=sorted(set(ids));k=len(unique)
        block=np.array([[x==u for x in ids] for u in unique],int)
        # Resample whole clusters and seed pairs, preserving episode weights within clusters.
        w=rng.multinomial(k,[1/k]*k,10000)
        sw=rng.multinomial(10,[.1]*10,10000)/10
        dist=((sw@v@block.T)*w).sum(1)/(w@block.sum(1))
        print(['app sets','task templates'][i],k,'crossed 95%',np.quantile(dist,[.025,.975]))
if __name__=='__main__':
    public()
    if '--private' in sys.argv:private()
