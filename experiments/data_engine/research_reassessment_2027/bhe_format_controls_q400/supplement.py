"""Descriptive decompositions and checks of the paired tables. Site-local inputs only."""
from export import *
from functools import lru_cache
@lru_cache
def boot():
    return dict(weights())
def bits(x):
    return x.sort_values(['seed','case'])
def cross(root,df,phase):
    rows=[];checks=[]
    loc={k:bits(x).set_index(['seed','case'],verify_integrity=True) for k,x in df.groupby(['run','decoder','template','arm'])}
    tables=pd.read_csv(root/'transitions_pooled.csv')
    if phase=='P0':
        tables=tables[tables.kind.isin(['cross_run','archive'])]
    else:tables=tables[tables.kind=='repeat']
    for r in tables.itertuples(index=False):
        a,b=[loc[tuple(z.split('.'))] for z in [r.left,r.right]]
        z=a[a.group.isin(POPS[r.pop])]
        y=b.loc[z.index]
        assert len(z)==r.n and (z.group==y.group).all()
        key=dict(kind=r.kind,left=r.left,right=r.right,pop=r.pop,n=r.n)
        vals=y[MET]-z[MET]
        v=vals.to_numpy().reshape(8,-1,len(MET)).mean(1)*100
        draw=sum(boot()[g]@vals[z.group==g].to_numpy().reshape(-1,len(MET)) for g in POPS[r.pop])*100/r.n
        for j,m in enumerate(MET):
            assert vals[m].sum()==getattr(r,m+'_gained')-getattr(r,m+'_lost')
            l,u=np.quantile(draw[:,j],[.025,.975])
            rows.append(dict(key,metric=m,**stat(v[:,j]),boot_lo=l,boot_hi=u))
    write(root,'cross_run_changes',pd.DataFrame(rows))
def anchor(old,new):
    # Suffix hashes remain private. The reported counts include both directions.
    refs={}
    for path,run in old:
        for rel,sign in read(path/'production.seal').items():
            b=read(path/rel)
            if run=='GR' and b['mode']!='F':continue
            for r in b['rows']:
                if r['cell'] in ['Q4','Q7','R','N']:
                    assert r['hash']==sha(dump([r['ids'],r['text']]))
                    refs[b['seed'],b['arm'],'IN' if r['cell']=='Q7' else r['cell'],r['i']]=r['hash']
    seen={};out=[];comp=[];meta=read(D/'meta.json')
    inputs=read(D/'inputs.json')
    for rel,sign in read(new/'production.seal').items():
        assert digest(new/rel)==sign
        b=read(new/rel)
        for r in b['rows']:
            key=(b['seed'],b['arm'],r['cell'],r['i'])
            assert key not in seen
            seen[key]=r['hash']
            if key in refs:
                comp.append(dict(seed=key[0],arm=key[1],template=key[2],group=meta[str(key[3])]['group'],n=1,changed=int(refs.pop(key)!=r['hash'])))
    assert not refs and len(comp)==14112
    for i,x in inputs.items():
        for a,b in itertools.combinations(sorted(x),2):
            same=x[a]['ids']==x[b]['ids']
            assert same==(x[a]['text']==x[b]['text'])
            n=sum(seen[s,arm,a,int(i)]!=seen[s,arm,b,int(i)] for s in SEEDS for arm in 'SZ')
            out.append(dict(first=a,second=b,group=meta[i]['group'],screens=1,identical=int(same),n=16,same_input_trials=16*int(same),same_input_output_changes=n*int(same),all_changes=n,delta=len(x[b]['ids'])-len(x[a]['ids'])))
    assert len(seen)==35952
    write(O,'anchor_suffix_drift',pd.DataFrame(comp).groupby(['seed','arm','template','group']).sum().reset_index())
    x=pd.DataFrame(out)
    idx=['first','second','group']
    y=x.groupby(idx)
    totals=y.sum().drop(columns='delta')
    for k in ['mean','min','max','median']:totals['tokens_second_minus_first_'+k]=y.delta.agg(k)
    write(O,'input_identity',totals.reset_index())
    log('identical unpadded input pairs',totals.same_input_trials.sum(),'output changes',totals.same_input_output_changes.sum())
def original(df,source):
    # Exact archived bootstrap replication in original order, independent of new randomized order.
    a=df[df.run=='RN']
    ids=read(source/'freeze.json')['eligible'];mp=read(D/'link.json')
    arrays=[a[(a.arm==arm)&(a.template==h)].pivot(index='seed',columns='case',values='Y').loc[SEEDS,[mp[str(i)] for i in ids]].to_numpy() for arm in 'SZ' for h in 'RN']
    sr,sn,zr,zn=arrays
    vals=np.stack([sn-sr,zn-zr,zn-zr-sn+sr,zr-sr,zn-sn])
    rng=np.random.default_rng(20261230)
    sw=rng.multinomial(8,[1/8]*8,size=10000)
    ew=rng.multinomial(41,[1/41]*41,size=10000)
    x=np.einsum('bs,kse,be->bk',sw,vals,ew,optimize=True)
    assert sorted(x.tolist())==pd.read_csv(P/'bootstrap_draws.csv').values.tolist()
    hist=pd.read_csv(source/'estimates.csv')
    np.testing.assert_allclose(hist.estimate_pp,vals.mean((1,2))*100)
    np.testing.assert_allclose(hist[['boot_lo','boot_hi']],np.quantile(x,[.025,.975],axis=0).T*100/328)
    write(P,'original_transfer',hist)
    # Check historical family-level estimates again from the unlinked export.
    src=V.parent/'bhe_grammar_q400'/'results'/GRAMMAR
    focal=pd.read_csv(src/'focal.csv');write(P,'original_grammar',focal)
    x=df[df.run=='GR']
    for fam,cells in [('T',['Q3','Q4','Q5']),('X',['Q6','Q7'])]:
        u=x[x.template.isin(cells)].groupby(['seed','arm','decoder']).Y.mean().unstack(['arm','decoder'])*100
        a=u['Z','G']-u['S','G'];b=u['Z','F']-u['S','F']
        for j,v in [('delta_G',a),('Gamma',a-b)]:
            r=focal[(focal.family==fam)&(focal.estimate==j)].iloc[0]
            z=stat(v,True)
            np.testing.assert_allclose([z['pp'],z['lo'],z['hi'],z['p'],z['flip']],r[['mean','lo','hi','p','sign_flip_p']].astype(float))
    # No operation labels or case keys in the released breakdown.
    write(P,'exclusions',pd.DataFrame([dict(reason=k,episodes=v) for k,v in read(source/'coverage.json')['by_first_failure'].items()]))
def privacy(df,root):
    # Report how many trajectories would be isolated by exact vectors and input attributes.
    stats=[]
    for r,rows in df.groupby('run'):
        x=rows.sort_values(['decoder','template','arm','seed']).groupby('case')
        for feature in ['length','Y','I']:
            b=x[feature].agg(tuple).value_counts()
            stats.append(dict(run=r,field=feature,episodes=len(x),unique_profiles=len(b),singletons=int((b==1).sum())))
    write(root,'linkage_audit',pd.DataFrame(stats))
def main(phase):
    old=pd.concat([load(k) for k in ['V9','GR','RN']],ignore_index=True)
    if phase=='P0':
        original(old,P.parent)
        cross(P,old,phase)
        privacy(old,P)
    else:
        assert phase=='P1'
        x=load('P1')
        cross(O,pd.concat([old,x],ignore_index=True),phase);privacy(x,O)
        anchor([(Path(sys.argv[2]),'GR'),(Path(sys.argv[3]),'RN')],D)
    log('supplement complete',phase)
if __name__=='__main__':main(sys.argv[1])
