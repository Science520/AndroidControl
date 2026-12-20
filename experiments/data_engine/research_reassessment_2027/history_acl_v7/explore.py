"""Exploratory v6 checks. Read only saved scores. Never load a model."""
import json, csv
from pathlib import Path
import pandas as pd
from scipy.stats import t
D=Path(__file__).resolve().parent
P=D.parent/'history_acl_v6/private'
N=D.parent/'history_acl_v4/private'
def read(p):return json.loads(p.read_bytes())
def audit():
    assert sum(x[1] in {z[1] for z in read(N/'N.groups')} for x in read(P/'R.groups'))==276
    assert not any(x['action']=='wait' for x in read(N/'N.gold').values())
    tables=[]
    for f in sorted(P.glob('transfer*-1/launch.json')):
        for j,v in read(f)['tasks'].items():
            tables.append(pd.DataFrame(read(f.parent/j/'scores')).assign(seed=v['seed'],arm=v['c']))
    a=pd.concat(tables,ignore_index=True)
    a['wait']=a.decl=='wait'
    a['form']=a.cell.str[0]
    a['format']=a.cell.str[3].mask(a.cell.str[2]=='e','e')
    n=a[a.panel=='N']
    counts=n.groupby(['arm','form','format']).agg(n=('M','size'),missing=('M','sum'),agree=('Y','sum'),wait=('wait','sum'))
    print(counts)
    assert list(counts.loc['complete','T'].missing)==[2171,1075,858]
    for arm in ('match','mismatch'):
        r=counts.loc[arm,'T']
        assert r.n.sum()==30910 and r.missing.sum()==0
    counts.to_csv(D/'exploratory_counts.csv')
    estimates={}
    def add(name,u):
        assert len(u)==5 and u.notna().all()
        estimates[name]=u*100
    def delta(df,k):
        v=df.groupby(['seed','arm'])[k].mean().unstack()
        return v[['match','mismatch']].mean(axis=1)-v.complete
    for k in ('Y','A','wait'):
        for z in 'HT':add(z+k,delta(n[n.form==z],k))
    add('Gamma',(estimates['TY']-estimates['HY'])/100)
    add('devHY',delta(a[(a.form=='H')&(a.panel=='dev')],'Y'))
    c=n[n.arm=='complete'].groupby(['seed','cell']).M.mean().unstack()
    for fmt in 'bp':
        for o,h in [('a','k'),('k','a')]:
            add(fmt+o,c['T'+o+o+fmt]-c['T'+h+o+fmt])
    add('prose_word',(estimates['pa']-estimates['pk'])/200)
    v=n[n.form=='T'].pivot(index=['seed','i','cell'],columns='arm',values=['M','Y','decl'])
    for arm in ['match','mismatch']:
        z=v.M.complete==1
        y=v.Y[arm].astype(float)-v.Y.complete.astype(float)
        print(arm,z.mean(),y[z].mean(),(y*~z).mean(),y.mean(),(v.decl[arm][z]==v.decl.complete[z]).mean())
    df=pd.DataFrame(estimates)
    df.to_csv(D/'exploratory_seed.csv')
    r=df.sem()*t.ppf(.975,4)
    out=pd.DataFrame(dict(pp=df.mean(),lo=df.mean()-r,hi=df.mean()+r))
    print(out)
    print(n.groupby(['arm','form'])[['Y','A','wait']].mean())
    out.to_csv(D/'exploratory.csv')
if __name__=='__main__':audit()
