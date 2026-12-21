"""CPU post-run verification from published counts, with optional private provenance."""
from pathlib import Path
import csv,sys,json,math,hashlib
from collections import Counter,defaultdict
from statistics import mean,stdev
from scipy.stats import t
D=Path(__file__).resolve().parents[1]
Q=D/'private'
def read(p):return json.loads(p.read_bytes())
def table(k):
    with (D/(k+'.csv')).open() as f:return list(csv.DictReader(f))
def close(x,y):assert abs(float(x)-float(y))<1e-8,(x,y)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def public():
    obs=defaultdict(Counter)
    amounts=Counter()
    for r in table('counts'):
        group,s,arm,p,c=[r[k] for k in ['phase','seed','arm','panel','cell']]
        n=int(r['n'])
        assert n==dict(R=277,N=562,dev=16)[p]
        assert n==sum(int(r[k]) for k in ('I','Y','W'))
        amounts[group]+=n
        if group=='train' and p=='R':
            for label in (['reminder'] if c[-1] in 'rq' else [c[0]]+(['joint'] if c in ('Teep','Tkep') else [])):
                obs[int(s),arm,label].update({k:int(r[k]) for k in ('n','Y','M','I','W','wait','status','extra','A')})
    assert amounts==Counter(train=145000,extra=24930,field=25852)
    v={r['contrast']:r for r in table('contrasts')}
    per={(r['contrast'],int(r['seed'])):r['pp'] for r in table('seeds')}
    def check(k,z):
        for i,x in z.items():close(x,per[k,i])
        m=mean(z.values())
        se=stdev(z.values())/math.sqrt(len(z))
        d=t.ppf(.975,len(z)-1)*se
        for a,x in zip(['pp','lo','hi','p'],[m,m-d,m+d,t.sf(abs(m)/se,9)*2 if se else float(m==0)]):close(x,v[k][a])
        print(k,'pp and 95% interval',*[round(x,4) for x in (m,m-d,m+d)])
        return m,m-d,m+d
    seeds=range(5106,5116)
    for form,k,ref,name in [('joint','M','complete','joint_M'),('H','Y','complete','H_Y_complete'),('H','Y','type','H_Y_type'),('T','Y','complete','T_Y_complete'),('X','extra','complete','X_extra_complete')]:
        n=dict(joint=554,H=1662,T=1662,X=1108)[form]
        assert all(obs[s,a,form]['n']==n for s in seeds for a in ('complete','type','mixed'))
        x={s:100*(obs[s,'mixed',form][k]-obs[s,ref,form][k])/n for s in seeds}
        m,l,h=check(name,x)
        if form=='joint':assert max(x.values())<0 and h<0 and sum(obs[s,'mixed',form]['M'] for s in seeds)==0
        if name=='H_Y_complete':assert l>-2
    assert read(D/'decision.json')['joint']
    b=defaultdict(int)
    for r in table('field_counts'):b[int(r['seed']),r['cell']]+=int(r['sum'])
    check('B_interaction',{s:100*(b[s,'Teeb']+b[s,'Tkab']-b[s,'Tkeb']-b[s,'Teab'])/1124 for s in range(5101,5111)})
    checks=table('capability')
    assert len(checks)==30 and all(int(r['Y'])>=18 and int(r['I'])<2 and int(r['hit'])>=.30*int(r['click']) for r in checks)
    print('all 30 capability checks passed, observations',dict(amounts))
    for f in ['joint','H','T','X','reminder']:
        for arm in ['complete','type','mixed']:
            z=sum((obs[s,arm,f] for s in seeds),Counter())
            if z:print(f,arm,dict(z))
def private():
    for f,h in read(D/'continuation.json')['hashes'].items():assert digest(D/f)==h,f
    for f in (Q/'postrun.sha256').read_text().splitlines():
        h,p=f.split('  ',1)
        assert digest(Q/'postrun'/p)==h
    assert int((Q/'driver.exit').read_text())==0 and int((Q/'rescore.ok').read_text())==195782
    hours=Counter()
    receipts=exp=rows=0
    for p in Q.glob('*-1/launch.json'):
        a=read(p.parent/'audit.json')
        assert a['verified'] and a['success']==(p.parent.name!='probea0-1')
        receipts+=a['receipts']
        for j,u in read(p)['tasks'].items():
            if u['n']:
                exp+=sum(1 for _ in (p.parent/j/'exposures').open())
                assert read(p.parent/j/'checked.json')['fit']['steps']==1500
            if u['r']:rows+=sum(1 for _ in (p.parent/j/'outputs').open())
    for r in map(json.loads,(Q/'budget.jsonl').read_text().splitlines()):
        if 'actual' in r:hours[1 if r['name'].startswith('probe') else 2]+=r['actual']
    assert (rows,exp,receipts)==(195782,210000,74)
    assert hours[1]<=6 and hours[2]<=36 and 149.287+sum(hours.values())<192
    assert 703700+rows+192<=900000 and 586208+exp<=800000
    assert all(not r['unassigned_zero'] for r in read(D/'restoration.json')['cards'])
    print('independent ledger',rows,exp,receipts,hours)
if __name__=='__main__':
    public()
    if '--private' in sys.argv:private()
