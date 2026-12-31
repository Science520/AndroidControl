"""Private-input table builder. Only indicator marginals and restricted projections leave it."""
from study import *
from analysis_domain import *
from pairs import paired
import collections, itertools, secrets
TRANSFER='20261230T160011Z-c8d4'
GRAMMAR='20261230T100742Z-a21e'
P=B.parent/'bhe_history_transfer_q400'/'results'/TRANSFER/'paper_export'
def write(root,name,df):
    assert len(df),name
    df.to_csv(root/(name+'.csv'),index=False,float_format='%.12g',lineterminator='\n')
def load(run):
    src,n=dict(V9=('v9',57600),GR=('grammar',64000),RN=('transfer',1312),P1=('scores',35952))[run]
    meta=read(D/'meta.json');mapping=read(D/'link.json')
    arr=[]
    for z in map(json.loads,(D/(src+'.jsonl')).open()):
        i=str(z['i']);m=meta[i];h=z['cell']
        length=m['lengths' if run in ('RN','P1') else 'old'][h]
        arr.append(dict(run=run,decoder=z.get('mode','F'),template=h,arm=z['arm'],seed=z['seed'],case=mapping[i],
              group=m['group'],taps=m['taps'],events=m['events'],length=length,
              band=np.searchsorted([637,653,673],m['lengths']['R'])+1,delta=length-m['lengths']['R'],
              decl=z['decl'],E=z['extra'],arg=z['A']*z['W'],unknown=int(z['literal']==-1),
              **{k:int(z[k]) for k in MET if k not in ['E','arg','unknown']}))
    b=pd.DataFrame(arr);assert len(b)==n and not b.duplicated(['run','decoder','template','arm','seed','case']).any()
    assert (b.Y+b.I+b.W==1).all() and (b.status+b.unknown<=1).all()
    return b
def trial(root,name,df):
    # Explicitly unlinked trial multiset: no source order or longitudinal fingerprint.
    keys=['run','decoder','template','arm','seed','group']+MET
    x=df[keys].sort_values(keys,ignore_index=True)
    write(root,name,x)
    pd.testing.assert_frame_equal(x,pd.read_csv(root/(name+'.csv'),keep_default_na=False),check_dtype=False)
def lengths(root,df):
    x=df.drop_duplicates(['run','template','case']).copy()
    out=[]
    for pop,gs in POPS.items():
        u=x[x.group.isin(gs)]
        for (r,h),z in u.groupby(['run','template']):
            if len(z)!=sum(SIZE[g] for g in gs):continue
            q=dict(run=r,template=h,pop=pop,n=len(z))
            for k in ['length','delta','events','taps']:
                a=z[k]
                for stat,v in [('mean',a.mean()),('sd',a.std()),('min',a.min()),('p25',a.quantile(.25)),('median',a.median()),('p75',a.quantile(.75)),('max',a.max())]:
                    q[k+'_'+stat]=v
            out.append(q)
    write(root,'lengths',pd.DataFrame(out))
    parts=[]
    for k in ['taps','events','band']:
        by=['run','decoder','template','arm',k]
        x=df.groupby(by)[MET].sum()
        x['n']=df.groupby(by).size()
        x['stratum']=k
        parts.append(x.reset_index().rename(columns={k:'level'}))
    u=pd.concat(parts)
    for k in MET:u[k+'_pct']=100*u[k]/u.n
    write(root,'strata',u)
def secondary(root,df):
    trans,ep,overlap=paired(df)
    if root==O:
        trans=trans[trans.left.str.startswith('P1.')|trans.right.str.startswith('P1.')]
        ep=ep[ep.left.str.startswith('P1.')|ep.right.str.startswith('P1.')]
    write(root,'transitions',trans);write(root,'episode_switches',ep)
    keys=['kind','left','right','pop']
    tot=trans.drop(columns=['seed']).groupby(keys).sum()
    for c in list(tot.columns):
        if c!='n':tot[c+'_pct']=100*tot[c]/tot.n
    write(root,'transitions_pooled',tot.reset_index())
    if root==P:
        write(root,'matched41_transitions',trans[trans['pop']=='named'])
        write(root,'repair_overlap',overlap)
        pooled=overlap.drop(columns='seed').groupby(['template','pop','endpoint']).sum()
        for k in ['both','bhe_only','grammar_only','neither']:pooled[k+'_pct']=100*pooled[k]/pooled.n.replace(0,np.nan)
        write(root,'repair_pooled',pooled.reset_index())
        for a,g,l in [('S',28,33),('Z',29,27)]:
            r=trans[(trans.left=='RN.F.R.'+a)&(trans.right=='RN.F.N.'+a)]
            assert (r.Y_gained.sum(),r.Y_lost.sum())==(g,l)
        r=trans[(trans.kind=='decoder')&(trans['pop']=='all')&trans.left.str.contains(r'Q[67]')]
        assert r.n.sum()==12800 and r.filtered_to_raw_changed.sum()==0
def examples(df):
    x=df[df.run=='RN'].set_index(['case','seed','template','arm']).Y.unstack(['template','arm']).sort_index()
    out=[]
    for a,b in product([0,1],repeat=2):
        u=x[(x['N','S']==a)&(x['N','Z']==b)]
        if len(u):out.append(dict(condition='N',sham=a,bhe=b,eligible_pairs=len(u)))
    for a in 'SZ':
        for b in [0,1]:
            u=x[(x['R',a]==b)&(x['N',a]==1-b)]
            if len(u):out.append(dict(arm=a,replay=b,named=1-b,eligible_pairs=len(u)))
    (P/'redacted_examples.json').write_text(json.dumps(dict(selection='First private randomized token then seed per nonempty class. Only the observed binary pair and its frequency are retained.',examples=out),indent=2)+'\n')
def focal_projection(df,est):
    # Each test pair has only the four necessary S/Z endpoint bits. No other attributes.
    for name,h,k,m,groups in [('L','TJ','TP','M',['named','other']),('K','IN','OUT','E',STRATA)]:
        a=df[df.template.isin([h,k])].pivot(index=['group','case','seed'],columns=['arm','template'],values=m)
        for g in groups:
            x=a.loc[g].sort_index()
            assert len(x)==SIZE[g]*8
            x.columns=[arm+'_'+mode for arm,mode in x.columns]
            # Project the signed difference only. Pool identical seed profiles.
            v=np.stack([(x[arm+'_'+h]-x[arm+'_'+k]).to_numpy().reshape(-1,8) for arm in 'SZ'],axis=1)
            for i,(lab,y) in enumerate([('S',v[:,0]),('S-Z',v[:,0]-v[:,1])]):
                file=D/f'{name}_{g}_{lab}.npy'
                if not file.exists():np.save(file,y)
                else:assert np.array_equal(np.load(file),y)
    # Publish numerical draws with sample order removed, never the projection rows.
    vals=[]
    for name in ['L','K']:
        for arm in ['S','S-Z']:
            draw=np.zeros(10000);n=0
            for g,w in weights():
                if name=='L' and g=='none':continue
                y=np.load(D/f'{name}_{g}_{arm}.npy')
                draw+=w@y.T.flatten()
                n+=len(y)
            v=draw*100/(8*n)
            r=est[est.test==name+'_'+arm].iloc[0]
            np.testing.assert_allclose(np.quantile(v,[.025,.975]),[r.boot_lo,r.boot_hi],atol=1e-10)
            vals.append(v)
    write(O,'focal_draws',pd.DataFrame(np.stack(vals,axis=1),columns=['L_S','L_interaction','K_S','K_interaction']).sort_values(['L_S','L_interaction','K_S','K_interaction']))
def build(phase):
    private=read(D/'freeze.json')
    assert all(digest(B/f)==v for f,v in private['code'].items())
    assert all(digest(D/f)==v for f,v in {**private['archives'],**private['inputs']}.items())
    assert (D/'smoke.seal').exists()
    old=pd.concat([load(k) for k in ['RN','V9','GR']],ignore_index=True)
    if phase=='P0':
        root=P;root.mkdir(exist_ok=True)
        df=old
        a=df[df.run=='RN'];hist=df[df.run!='RN']
        trial(P,'transfer_scores_anonymized',a);trial(P,'historical_scores',hist)
        trial(P,'matched41_q400_scores',hist[hist.group=='named'])
        examples(a)
        write(P,'reference_reconciliation',pd.DataFrame(read(D/'reconciliation.json')))
        v=pd.DataFrame(read(D/'meta.json')).T
        rows=[dict(taps=j,candidates=len(x),retained=(x.group=='named').sum(),pct=100*(x.group=='named').mean()) for j,x in v.groupby('taps')]
        write(P,'eligibility_by_tap_count',pd.DataFrame(rows))
        data=read(Path(sys.argv[2])/'draws.json')
        assert len(data)==10000
        write(P,'bootstrap_draws',pd.DataFrame(sorted(data),columns=['d_S','d_Z','D','gap_R','gap_N']))
    else:
        assert phase=='P1' and (D/'production.seal').exists()
        df=load('P1');root=O
        trial(O,'trial_scores',df)
    lengths(root,df);log('trials verified',phase,len(df))
    agg,seed,est=evaluate(df)
    write(root,'summary',agg);write(root,'per_seed',seed);write(root,'contrasts',est)
    write(root,'selection',est[est.kind=='selection'])
    if phase=='P0':
        write(P,'matched41_summary',agg[agg['pop']=='named'])
        write(P,'matched41_paired_contrasts',est[est['pop']=='named'])
        secondary(P,df)
    else:
        write(O,'focal',est[est.test!=''])
        focal_projection(df,est)
        secondary(O,pd.concat([old,df],ignore_index=True))
    log('computed',phase,len(agg),len(est))
if __name__=='__main__':build(sys.argv[1])
