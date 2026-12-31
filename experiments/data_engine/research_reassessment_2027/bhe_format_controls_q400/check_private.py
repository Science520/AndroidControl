"""Independent site check of released per-trial bags and new crossed intervals."""
from export import *
from collections import Counter
def verify_boot(root,df):
    # Independent resampling with seed and episode axes expanded separately.
    # Do not use the estimator's flattened Kronecker weights.
    rng=np.random.Generator(np.random.PCG64(20261231))
    sw=rng.multinomial(8,[1/8]*8,size=10000)
    u={};index={}
    for g,n in SIZE.items():
        ew=rng.multinomial(n,[1/n]*n,size=10000)
        grouped=df[df.group==g].groupby(['run','decoder','template','arm'])
        rows=[];cols=[]
        for k,x in grouped:
            x=x.set_index(['case','seed'],verify_integrity=True).sort_index()
            assert len(x)==n*8
            assert index.setdefault(g,x.index).equals(x.index)
            rows.append(x[MET].to_numpy().reshape(n,8,len(MET)))
            cols.extend([k+(g,m) for m in MET])
        cube=np.concatenate(rows,axis=2)
        result=np.zeros((10000,len(cols)))
        for j in range(8):
            result+=(ew.astype(float)@cube[:,j,:])*sw[:,j,None]
        for k,v in zip(cols,result.T,strict=True):u[k]=v
    agg=pd.read_csv(root/'summary.csv')
    boot={}
    for r in agg.to_dict('records'):
        for m in MET:
            def key(p):return r['run'],r['decoder'],r['template'],r['arm'],p,m
            v=sum(u[key(g)] for g in POPS[r['pop']])*100/r['n']
            np.testing.assert_allclose(np.percentile(v,[2.5,97.5]),[r[m+'_blo'],r[m+'_bhi']],atol=1e-8)
            boot[key(r['pop'])]=v
    for r in pd.read_csv(root/'contrasts.csv').itertuples(index=False):
        def q(arm):
            x=boot[r.run,r.decoder,r.left,arm,r.pop,r.metric]
            if r.kind=='format':y=boot[r.run,r.decoder,r.right,arm,r.pop,r.metric]
            if r.kind=='selection':y=boot[r.run,r.decoder,r.left,arm,r.right,r.metric]
            if r.kind=='decoder':y=boot[r.run,'F',r.left,arm,r.pop,r.metric]
            if r.kind=='arm':y=boot[r.run,r.decoder,r.left,'S',r.pop,r.metric]
            return x-y
        v=q(r.arm[0])
        if '-' in r.arm:v=v-q(r.arm[2])
        np.testing.assert_allclose(np.percentile(v,[2.5,97.5]),[r.boot_lo,r.boot_hi],atol=1e-8)
        if isinstance(r.test,str):
            k=r.test.replace('S-Z','interaction')
            np.testing.assert_allclose(np.sort(v),np.sort(pd.read_csv(root/'focal_draws.csv')[k]),atol=1e-8)
    log('independent crossed intervals verified',len(boot))
def verify_source(root,df):
    private=read(D/'freeze.json')
    assert all(digest(B/k)==h for k,h in private['code'].items())
    assert all(digest(D/k)==h for k,h in {**private['inputs'],**private['archives']}.items())
    for run,n in [('V9',57600),('GR',64000),('RN',1312),('P1',35952)]:
        z=df[df.run==run]
        if z.empty:continue
        assert len(z)==n
        file=root/({'P1':'trial_scores','RN':'transfer_scores_anonymized'}.get(run,'historical_scores')+'.csv')
        export=pd.read_csv(file)
        export=export[export.run==run]
        assert Counter(z[list(export)].itertuples(index=False,name=None))==Counter(export.itertuples(index=False,name=None))
        if run=='P1':
            incoming={(v['seed'],v['arm'],v['cell'],v['i']):v for v in map(json.loads,(D/'scores.jsonl').open())}
            assert len(incoming)==35952
            for rel,h in read(D/'production.seal').items():
                assert digest(D/rel)==h
                b=read(D/rel)
                for r in b['rows']:
                    item=incoming.pop((b['seed'],b['arm'],b['mode'],r['i']))
                    assert item['sig']==r['sig'] and item['truncated']==r['cap']
            assert not incoming
    assert len(set(read(D/'link.json').values()))==400
    log('all private scores reconciled with trial multisets')
if __name__=='__main__':
    p0=sys.argv[1]=='P0'
    data=pd.concat([load(k) for k in (['RN','V9','GR'] if p0 else ['P1'])],ignore_index=True)
    root=P if p0 else O
    verify_source(root,data)
    verify_boot(root,data)
