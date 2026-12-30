from summary_stats import *
from scipy.stats import ttest_1samp
from statsmodels.stats.multitest import multipletests
import csv,io
def independent(scored,tables):
    # A second pass pairs trial outcomes in a dictionary, without the count table.
    units={}
    for z in scored:
        k=z['seed'],z['cell'],z['i']
        values=units.setdefault(k,{})
        key=z['arm']+z['mode']
        assert key not in values
        values[key]=int(z['Y'])
    assert len(units)==16000 and all(set(v)==set(CONDITIONS) for v in units.values())
    focal=pd.read_csv(io.StringIO(tables['focal.csv']))
    seeds=pd.read_csv(io.StringIO(tables['seed_effects.csv']))
    raw=[]
    for r in focal.itertuples():
        xs=[]
        for s in SEEDS:
            total=0
            for c in FAM[r.family]:
                for i in range(400):
                    z=units[s,c,i]
                    total+=z['ZG']-z['SG'] if r.estimate=='delta_G' else (z['ZG']-z['ZF'])-(z['SG']-z['SF'])
            xs.append(total/(4*len(FAM[r.family])))
        target=seeds[(seeds.family==r.family)&(seeds.metric=='Y')].sort_values('seed')[r.estimate]
        assert np.allclose(xs,target,atol=1e-12,rtol=0)
        assert np.isclose(r.mean,sum(xs)/8)
        if np.ptp(xs):
            test=ttest_1samp(xs,0)
            assert np.allclose(test.confidence_interval(),[r.lo,r.hi]) and np.isclose(test.pvalue,r.p)
            raw.append(test.pvalue)
        else:
            assert r.lo==r.hi and r.degenerate
            raw.append(float(xs[0]==0))
    assert np.allclose(multipletests(raw,method='holm')[1],focal.holm)
    log('independent trial-pair path and scipy/statsmodels matched all four contrasts')
def transitions(df):
    pairs=['seed','cell','i']
    out=[]
    for left,right in [('SF','SG'),('ZF','ZG'),('SG','ZG')]:
        a,b=[df[(df.arm==x)&(df['mode']==m)].set_index(pairs,verify_integrity=True).sort_index() for x,m in (left,right)]
        assert len(a)==len(b)==16000 and (a.sig==b.sig).all()
        z=pd.DataFrame(index=a.index)
        for i,j in product('IWY',repeat=2):z[i+'_to_'+j]=a[i]*b[j]
        z['wins']=(1-a.Y)*b.Y;z['losses']=a.Y*(1-b.Y)
        z['decl_changes']=(a.decl!=b.decl).astype(int)
        z['operation_changes']=((a.decl!='-')&(b.decl!='-')&(a.decl!=b.decl)).astype(int)
        z['A_gained']=(1-a.A)*b.A;z['A_lost']=a.A*(1-b.A)
        z['n']=1
        u=z.groupby(['seed','cell']).sum().reset_index()
        u['pair']=left+'_'+right
        assert (u[[i+'_to_'+j for i,j in product('IWY',repeat=2)]].sum(axis=1)==400).all()
        out.append(u)
    return pd.concat(out,ignore_index=True)
def analyze():
    report=read(O/'scoring.json')
    assert digest(D/'scored.jsonl')==report['scored'] and digest(D/'reference_F.jsonl')==report['reference']
    data=[json.loads(l) for l in (D/'scored.jsonl').open()]
    df=pd.DataFrame(data)
    assert len(df)==64000 and not df.duplicated(GROUP+['i']).any()
    assert (df.groupby(['seed','cell','i']).sig.nunique()==1).all()
    counts=df.groupby(GROUP)[METRICS].sum().reset_index()
    counts['n']=df.groupby(GROUP).size().values
    counts=counts[GROUP+['n']+METRICS]
    tables=tabulate(counts)
    independent(data,tables)
    tables['counts.csv']=frame(counts)
    trans=transitions(df)
    tables['transitions.csv']=frame(trans)
    trans['family']=np.where(trans.cell.isin(FAM['T']),'T','X')
    tables['transitions_family.csv']=frame(trans.drop(columns=['cell','seed']).groupby(['family','pair']).sum().reset_index())
    codes=df.assign(condition=df.arm+df['mode'])
    cube={}
    for fam,cs in FAM.items():
        m=codes[codes.cell.isin(cs)].groupby(['condition','seed','i']).Y.sum()
        assert len(m)==4*8*400
        cube[fam]=np.stack([m.loc[k].unstack('i').loc[list(SEEDS),range(400)].to_numpy() for k in CONDITIONS])
    log('crossed bootstrap',10000)
    tables['bootstrap.csv'],tables['bootstrap_draws.csv']=crossed(cube)
    keys=['seed','arm','cell']
    old=pd.DataFrame([json.loads(l) for l in (D/'reference_F.jsonl').open()])
    idx=['seed','arm','cell','i']
    current=df[df['mode']=='F'].set_index(idx,verify_integrity=True).sort_index()
    old=old.set_index(idx,verify_integrity=True).sort_index()
    assert len(old)==len(current)==32000 and old.index.equals(current.index)
    compare='Y I M extra A filtered wrong'.split()
    archived=pd.read_csv(V/'counts9_b.csv')
    archived=archived[archived.arm.isin(['Z','S'])&archived.cell.isin(CEL)].set_index(keys,verify_integrity=True).sort_index()
    a=old.groupby(keys)[compare].sum();b=current.groupby(keys)[compare].sum()
    assert len(a)==80 and (archived.n==400).all() and (a==archived[compare]).all().all()
    matched=current.same_ids==1
    assert (current.loc[matched,METRICS]==old.loc[matched,METRICS]).all().all()
    d=current.groupby(keys)[['same_ids','same_text']].sum().astype(int)
    d['n']=400
    for k in compare:
        d[k+'_old']=a[k];d[k+'_new']=b[k];d[k+'_change']=b[k]-a[k]
    tables['free_comparison.csv']=frame(d.reset_index())
    for name,value in tables.items():put(O/name,value)
    aggregate_verify(O)
    log('archived scores matched, F suffix and text matches',int(d.same_ids.sum()),int(d.same_text.sum()))
    log('all statistical exports verified')
if __name__=='__main__':analyze()
