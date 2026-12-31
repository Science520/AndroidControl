"""Public aggregate verifier. No private data or remote calls. Python 3.13."""
from pathlib import Path
import hashlib,itertools,math,json
import numpy as np
import pandas as pd
from scipy.stats import t
if not __debug__:raise RuntimeError('Run without -O')
ROOT=Path(__file__).resolve().parent
M='Y I W A M E filtered truncated status unknown arg'.split()
K='run decoder template arm seed'.split()
POPS=dict(all=['named','other','none'],named=['named'],rest=['other','none'],tap=['named','other'],other=['other'],none=['none'])
SIZES=dict(named=41,other=262,none=97)
SEEDS=list(range(5116,5124))
def check_hashes(root):
    seen=set()
    for l in (root/'SHA256SUMS').read_text().splitlines():
        h,k=l.split('  ',1)
        assert k not in seen and not Path(k).is_absolute() and '..' not in Path(k).parts
        seen.add(k)
        assert hashlib.sha256((root/k).read_bytes()).hexdigest()==h,k
    expected={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and '__pycache__' not in f.parts and f.name!='SHA256SUMS'}
    assert expected==seen,expected^seen
    return len(seen)
def read(r,k):return pd.read_csv(r/(k+'.csv'),keep_default_na=False)
def near(x,y):
    np.testing.assert_allclose(np.asarray(x,dtype=float),np.asarray(y,dtype=float),rtol=1e-9,atol=2e-9)
def interval(x):
    a=np.asarray(x,float)
    h=t.ppf(.975,7)*a.std(axis=0,ddof=1)/np.sqrt(8)
    return a.mean(axis=0),a.mean(axis=0)-h,a.mean(axis=0)+h
def verify_counts(root,df):
    assert list(df)==K+['group']+M
    assert df[M].isin([0,1]).all().all() and set(df.arm)=={'S','Z'} and set(df.seed)==set(SEEDS)
    assert (df.I+df.Y+df.W==1).all() and (df.M<=df.I).all() and (df.filtered>=df.Y).all()
    assert (df.W*df.A==df.arg).all() and (df.status+df.unknown<=1).all()
    design={'V9':('F',[f'Q{i}' for i in range(1,10)]),'GR':('FG',[f'Q{i}' for i in range(3,8)]),'RN':('F',['R','N']),'P1':('F',['R','N','IN','OUT','Q4','TJ','TP'])}
    expected={}
    for run in set(df.run):
        dec,hs=design[run]
        for d,h,a,s in itertools.product(dec,hs,'SZ',SEEDS):
            gs=['named'] if h=='N' or run=='RN' else ['named','other'] if h in ['TJ','TP'] else list(SIZES)
            for g in gs:expected[run,d,h,a,s,g]=SIZES[g]
    assert df.groupby(K+['group']).size().to_dict()==expected
    raw=df.groupby(K+['group'])[M].sum().to_dict('index')
    seed=read(root,'per_seed');agg=read(root,'summary')
    assert not seed.duplicated(K+['pop']).any()
    expected_rows={k[:-1]+(p,) for k in expected for p,gs in POPS.items() if all(k[:-1]+(g,) in expected for g in gs)}
    assert set(seed[K+['pop']].itertuples(index=False,name=None))==expected_rows
    for r in seed.to_dict('records'):
        key=tuple(r[k] for k in K)
        gs=POPS[r['pop']]
        assert r['n']==sum(SIZES[g] for g in gs)
        for m in M:assert r[m]==sum(raw[key+(g,)][m] for g in gs)
    idx=K[:-1]+['pop']
    x=seed.groupby(idx)[['n']+M].sum().sort_index()
    a=agg.set_index(idx).sort_index()
    assert x.index.equals(a.index)
    near(x,a[['n']+M])
    for d in [seed,agg]:
        for m in M:near(d[m]*100/d.n,d[m+'_pct'])
    ordered=seed.sort_values(idx+['seed'])
    for m in M:
        mean,l,h=interval(ordered[m+'_pct'].to_numpy().reshape(-1,8).T)
        near(a[m+'_pct'],mean);near(a[m+'_lo'],l);near(a[m+'_hi'],h)
        assert (a[m+'_blo']<=a[m+'_bhi']).all()
    return seed
def check_estimates(root,seed):
    est=read(root,'contrasts')
    values={k:{m:100*g[m].to_numpy()/g.n.to_numpy() for m in M} for k,g in seed.sort_values('seed').groupby(K[:-1]+['pop'])}
    raw={}
    for r in est.itertuples(index=False):
        def value(a,h,pop=None,d=None):return values[r.run,d or r.decoder,h,a,pop or r.pop][r.metric]
        def diff(a):
            first=value(a,r.left)
            if r.kind=='arm':second=value('S',r.left)
            elif r.kind=='selection':second=value(a,r.left,r.right)
            elif r.kind=='decoder':second=value(a,r.left,d='F')
            else:
                assert r.kind=='format'
                second=value(a,r.right)
            return first-second
        v=diff(r.arm[0])
        if '-' in r.arm:v=v-diff(r.arm[-1])
        near([getattr(r,'s'+str(s)) for s in SEEDS],v)
        near([getattr(r,'omit'+str(s)) for s in SEEDS],[(v.sum()-x)/7 for x in v])
        near([r.pp,r.lo,r.hi],interval(v))
        assert r.pos==sum(v>1e-10) and r.neg==sum(v< -1e-10) and r.tie==sum(abs(v)<=1e-10)
        assert r.boot_lo<=r.boot_hi
        if r.test:
            if np.ptp(v)>1e-10:
                p=2*t.cdf(-abs(v.mean()/(v.std(ddof=1)/8**.5)),7)
                near(r.p,p)
            else:
                assert r.p==''
                p=1
            raw[r.test]=p
            flip=sum(abs(np.dot(s,v))>=abs(sum(v))-1e-9 for s in itertools.product([-1,1],repeat=8))/256
            near(flip,r.flip)
    if raw:
        assert set(raw)=={'L_S','L_S-Z','K_S','K_S-Z'}
        prev=0
        for j,key in enumerate(sorted(raw,key=raw.get)):
            prev=max(prev,min(1,(4-j)*raw[key]))
            near(prev,est.loc[est.test==key,'holm'].item())
    return est
def transitions(root,seed):
    tr=read(root,'transitions')
    assert (tr[[a+'_to_'+b for a,b in itertools.product('IWY',repeat=2)]].sum(axis=1)==tr.n).all()
    assert (tr.I_to_Y+tr.W_to_Y==tr.Y_gained).all() and (tr.Y_to_I+tr.Y_to_W==tr.Y_lost).all()
    assert (tr.I_to_Y==tr.invalid_to_match).all() and (tr.I_to_Y+tr.I_to_W==tr.invalid_to_valid).all()
    loc=seed.set_index(K+['pop']).to_dict('index')
    for row in tr.itertuples(index=False):
        x,y=[loc[tuple(z.split('.'))+(row.seed,row.pop)] for z in [row.left,row.right]]
        for m in M:assert y[m]-x[m]==getattr(row,m+'_gained')-getattr(row,m+'_lost')
        for m in 'IWY':
            assert sum(getattr(row,m+'_to_'+j) for j in 'IWY')==x[m]
            assert sum(getattr(row,j+'_to_'+m) for j in 'IWY')==y[m]
    k=['kind','left','right','pop']
    tot=tr.drop(columns='seed').groupby(k).sum().sort_index()
    report=read(root,'transitions_pooled').set_index(k).sort_index()
    assert tot.index.equals(report.index)
    near(tot,report[list(tot)])
    e=read(root,'episode_switches')
    for c,v in [('gain','Y_gained'),('loss','Y_lost'),('invalid_gain','I_gained'),('invalid_loss','I_lost')]:
        near((e[c]*e.episodes).groupby([e[i] for i in k]).sum(),tot[v])
    near(e.groupby(k).episodes.sum()*8,tot.n)
    return tr
def prior(seed,draws):
    rn=read(ROOT,'original_transfer')
    gr=read(ROOT,'original_grammar')
    assert len(gr)==4 and len(rn)==5
    for table in [rn,gr]:
        tests=[]
        for r in table.to_dict('records'):
            if table is rn:
                x=seed[(seed.run=='RN')&(seed['pop']=='named')].pivot(index='seed',columns=['template','arm'],values='Y_pct')
                ds=x['N','S']-x['R','S'];dz=x['N','Z']-x['R','Z']
                k=r['contrast'];v=dict(d_S=ds,d_Z=dz,D=dz-ds,gap_R=x['R','Z']-x['R','S'],gap_N=x['N','Z']-x['N','S'])[k]
                near(np.quantile(draws[k],[.025,.975])*100/328,[r['boot_lo'],r['boot_hi']])
                mu=r['estimate_pp']
            else:
                hs=['Q3','Q4','Q5'] if r['family']=='T' else ['Q6','Q7']
                d=seed[(seed.run=='GR')&(seed['pop']=='all')&seed.template.isin(hs)]
                x=d.groupby(['seed','arm','decoder']).Y_pct.mean().unstack(['arm','decoder'])
                v=x['Z','G']-x['S','G']
                if r['estimate']=='Gamma':v=v-x['Z','F']+x['S','F']
                mu=r['mean']
            near(interval(v),[mu,r['lo'],r['hi']])
            if r['p']!='':
                p=2*t.sf(abs(v.mean())/(v.std(ddof=1)/np.sqrt(8)),7)
                near(p,r['p']);tests.append((p,r['holm']))
        last=0
        for j,(p,h) in enumerate(sorted(tests)):
            last=max(last,min(1,p*(len(tests)-j)))
            near(last,h)
def supplement(root,seed):
    totals=read(root,'summary')
    strata=read(root,'strata')
    idx=K[:-1]
    for group in ('taps','events','band'):
        x=strata[strata.stratum==group].groupby(idx)[['n']+M].sum()
        y=totals.sort_values('n').drop_duplicates(idx,keep='last').set_index(idx).sort_index()
        assert x.index.equals(y.index)
        near(x,y[['n']+M])
    changes=read(root,'cross_run_changes')
    loc=seed.set_index(K+['pop']).to_dict('index')
    for r in changes.itertuples(index=False):
        x,y=[np.array([loc[tuple(k.split('.'))+(s,r.pop)][r.metric] for s in SEEDS]) for k in (r.left,r.right)]
        v=(y-x)*800/r.n
        near(interval(v),[r.pp,r.lo,r.hi])
        near(v,[getattr(r,'s'+str(s)) for s in SEEDS])
    selection=read(root,'selection')
    est=read(root,'contrasts')
    pd.testing.assert_frame_equal(selection,est[est.kind=='selection'].reset_index(drop=True),check_dtype=False)
def main():
    n=check_hashes(ROOT)
    h=read(ROOT,'historical_scores');rn=read(ROOT,'transfer_scores_anonymized')
    assert h.run.value_counts().to_dict()==dict(GR=64000,V9=57600) and len(rn)==1312
    q=read(ROOT,'matched41_q400_scores')
    assert q.equals(h[h.group=='named'].reset_index(drop=True))
    assert len(q[(q.run=='GR')&q.template.isin(['Q4','Q7'])])==2624
    assert len(q)==12464
    sel=read(ROOT,'eligibility_by_tap_count')
    assert list(sel.retained)==[0,38,3,0] and list(sel.candidates)==[97,175,89,39]
    assert sel.retained@sel.taps==44 and sel.candidates@sel.taps==470
    x=read(ROOT,'reference_reconciliation')
    assert x.checked.sum()==57600 and x.reference.sum()==32000 and x.discrepancies.sum()==0
    seed=verify_counts(ROOT,pd.concat([rn,h]))
    est=check_estimates(ROOT,seed)
    tr=transitions(ROOT,seed)
    for full,sub in [('summary','matched41_summary'),('contrasts','matched41_paired_contrasts'),('transitions','matched41_transitions')]:
        import csv
        v=list(csv.reader((ROOT/(full+'.csv')).open()))
        assert list(csv.reader((ROOT/(sub+'.csv')).open()))==[v[0]]+[r for r in v[1:] if r[v[0].index('pop')]=='named']
    overlap=read(ROOT,'repair_overlap')
    assert (overlap[['both','bhe_only','grammar_only','neither']].sum(axis=1)==overlap.n).all()
    assert rn.I.sum()==0 and rn.W.sum()==529
    for a,h,y,op in [('S','R',197,259),('S','N',192,255),('Z','R',196,259),('Z','N',198,259)]:
        z=rn[(rn.arm==a)&(rn.template==h)]
        assert (len(z),z.Y.sum(),z.A.sum())==(328,y,op)
    for a,g,l in [('S',28,33),('Z',29,27)]:
        z=tr[(tr.left=='RN.F.R.'+a)&(tr.right=='RN.F.N.'+a)]
        assert (z.Y_gained.sum(),z.Y_lost.sum())==(g,l)
    v=read(ROOT,'bootstrap_draws')
    assert len(v)==10000 and (v.d_Z-v.d_S==v.D).all() and (v.gap_N-v.gap_R==v.D).all()
    near(np.quantile(v.D,[.025,.975])*100/328,[-3.65853658537,7.92682926829])
    prior(seed,v)
    supplement(ROOT,seed)
    print('PASS P0',n,'hashes, 122912 historical rows, 12464 matched Q rows, transitions and paired estimates')
    return seed
if __name__=='__main__':main()
