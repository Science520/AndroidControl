"""Paired inference from complete count tables. No reference to expected results."""
from pathlib import Path
import numpy as np, pandas as pd, csv, json, sys
from scipy.stats import t
W=Path(__file__).resolve().parent
Q=W/'private'
def read(f):return json.loads(f.read_bytes())
def paired(vals):
    x=np.asarray(vals,float)
    assert np.isfinite(x).all() and len(x)>1
    avg=x.mean()
    se=x.std(ddof=1)/len(x)**.5
    half=t.ppf(.975,len(x)-1)*se
    p=2*t.sf(abs(avg/se),len(x)-1) if se else float(avg==0)
    leave=(sum(x)-x)/(len(x)-1)
    return dict(pp=float(avg),lo=float(avg-half),hi=float(avg+half),p=float(p),
                loo_min=float(min(leave)),loo_max=float(max(leave)))
def holm(rows):
    order=sorted(rows,key=lambda k:rows[k]['p'])
    floor=0.
    for i,k in enumerate(order):
        floor=max(floor,min(1.,rows[k]['p']*(len(order)-i)))
        rows[k]['holm']=floor

def decide(counts,stage='b'):
    main=stage=='b'
    seeds=list(range(5116,5124 if main else 5122))
    arms=['H','T','I','Z','S']+(['Sw','So','SC'] if main else [])
    cells=['Q'+str(i) for i in range(1,10)]+['Ts','XT'] if main else 'Q1 Q3 Q4 Q6 Q7 Q8 XT D'.split()
    sub=counts[counts.cell.isin(cells)]
    assert len(sub)==len(seeds)*len(arms)*len(cells) and (sub.n==400).all()
    for k in ['Y','extra','M','I','filtered']:
        assert ((sub[k]>=0)&(sub[k]<=sub.n)).all()
    assert (sub.M<=sub.I).all() and (sub.Y+sub.I<=sub.n).all()
    lookup=sub.set_index(['seed','arm','cell'],verify_integrity=True)
    T=['Q3','Q4']+(['Q5'] if main else [])
    X=['Q6','Q7']
    H=['Q1','Q2'] if main else ['Q1']
    def rate(a,cs,k):
        return np.array([np.mean([lookup.at[(s,a,c),k] for c in cs])/4 for s in seeds])
    def delta(a,b,cs,k):
        return paired(rate(a,cs,k)-rate(b,cs,k))
    r=dict(A1=delta('T','S',T,'M'),A2=delta('I','S',X,'extra'),A3=delta('T','S',X,'extra'))
    if main:r['A4']=delta('SC','Sw',T,'M')
    holm(r)
    for k,z in r.items():
        z['passed']=bool(z['holm']<.05 and (z['hi']<0 if k in ['A1','A2'] else z['lo']>0))
    pres={a:delta(a,'H',H,'Y') for a in ['T','I','Z','S']}
    for z in pres.values():z['clears_margin']=z['lo']>-1.25
    secondary={}
    if main:
        for name,cs,k in [('shortened',T,'M'),('surplus',X,'extra')]:
            h,w,o,s=[rate(a,cs,k) for a in ['H','Sw','So','S']]
            g=dict(spacing=paired((w-h+s-o)/2),order=paired((o-h+s-w)/2),interaction=paired(s-w-o+h))
            holm(g)
            secondary[name]=g
        g={c:delta('Z','S',[c],'extra') for c in ['Q8','Q9','XT']}
        holm(g)
        secondary['both']=g
    return dict(stage=stage,primary=r,dissociation=all(r[k]['passed'] for k in ['A1','A2','A3']),
                preservation=pres,secondary=secondary,insertion_omission=delta('I','S',T,'M'))

def collect(stage):
    result=[]
    for path in sorted(Q.glob(stage+'*-1/launch.json')):
        assert read(path.parent/'audit.json')['success']
        for job,t0 in read(path)['tasks'].items():
            if not t0['r']:continue
            z=pd.DataFrame(read(path.parent/job/'scores'))
            assert len(z)==t0['r'] and not z.duplicated(['cell','i']).any()
            for cell,g in z.groupby('cell'):
                row=dict(seed=t0['seed'],arm=t0['c'],cell=cell,n=len(g))
                for k in 'Y M extra filtered I A wait wrong old_name new_name click'.split():
                    row[k]=int(g[k].sum()) if k in g and g[k].notna().all() else None
                row['hit']=int((g.click*g.Y).sum())
                result.append(row)
    counts=pd.DataFrame(result)
    counts.to_csv(W/f'counts9_{stage}.csv',index=False)
    if stage=='b':
        out=decide(counts)
        (W/'decision9.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    if stage=='a':
        assert counts.n.sum()==135150
        report=['# Exploratory comparisons on Q','', 'Differences are paired over seeds in percentage points. Intervals are unadjusted.','',
                '| Arm | Contrast | Metric | Estimate | 95% interval |','|---|---|---|---:|---:|']
        old=historical()
        for arm in ['complete','deletion','insertion','both','sham']:
            sub=pd.concat([old,counts],ignore_index=True)
            sub=sub[sub.arm==arm]
            for a,b,k in [('Q3','D','Y'),('Ts','Q3','M'),('Hs','Q1','Y'),('X1','Q7','extra'),('X2','Q6','extra'),('C1','C2','Y')]:
                def v(c):
                    g=sub[sub.cell==c].sort_values('seed')
                    assert list(g.seed)==list(range(5106,5116))
                    return 100*g[k].values/g.n.values
                z=paired(v(a)-v(b))
                report.append(f"| {arm} | {a} minus {b} | {k} | {z['pp']:+.2f} | [{z['lo']:.2f}, {z['hi']:.2f}] |")
        (W/'STAGE1.md').write_text('\n'.join(report)+'\n')
    return counts
def historical():
    rows=[]
    for p in (W.parent/'history_acl_v8/private').glob('c*-1/launch.json'):
        if not p.parent.name.startswith(('cfit','cref')):continue
        for job,t0 in read(p)['tasks'].items():
            x=pd.DataFrame(read(p.parent/job/'scores'))
            for c,z in x[x.panel=='Q'].groupby('cell'):
                rows.append(dict(arm=t0['c'],seed=t0['seed'],cell=c,n=len(z),M=z.M.sum(),Y=z.Y.sum(),extra=z.extra.sum()))
    return pd.DataFrame(rows)
if __name__=='__main__':
    if sys.argv[1]=='check':
        assert decide(pd.read_csv(W/'counts9_b.csv'))==read(W/'decision9.json')
        print('Decisions reproduced from seed counts')
    else:collect(sys.argv[1])
