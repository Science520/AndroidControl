"""Public CPU audit. Standard library, NumPy, pandas and SciPy only."""
from pathlib import Path
from itertools import product
import hashlib,json,math
import pandas as pd,numpy as np
from scipy.stats import t as student
import measure
ROOT=Path(__file__).resolve().parent
O=ROOT/'results'/'20261231T074903Z-c0f1'
def digest(p):
    with open(p,'rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def read(p):return json.loads(p.read_bytes())
def csv(name):return pd.read_csv(O/(name+'.csv'),keep_default_na=False)
def close(a,b):np.testing.assert_allclose(a,b,rtol=1e-8,atol=2e-8)
def inventory():
    paths={}
    for line in (ROOT/'SHA256SUMS').read_text().splitlines():
        h,f=line.split('  ',1)
        assert f not in paths and Path(f).as_posix()==f and '..' not in Path(f).parts
        assert (ROOT/f).resolve().is_relative_to(ROOT) and h==digest(ROOT/f)
        paths[f]=h
    assert set(paths)=={str(p.relative_to(ROOT)) for p in ROOT.rglob('*') if p.is_file() and p.name!='SHA256SUMS' and '__pycache__' not in p.parts}
    v1=read(O/'freeze.json');v2=read(O/'freeze2.json')
    for k in 'run expected family_slots versions'.split():assert v1[k]==v2[k]
    for f,h in v2['code'].items():assert digest(ROOT/f)==h
    for f,h in v1['code'].items():
        if f!='infer.py':assert h==v2['code'][f]
    print('Integrity',len(paths),'files')
def totals():
    keys=['panel','model','block','origin','arm','cell']
    seed=csv('per_seed');z=csv('summary')
    metrics=list(z.columns[6:])
    pairs=csv('pairs');seen=csv('all_observed')
    assert len(pairs)==16 and len(seed)==pairs.paired.sum()*12
    small=seen.n<10
    assert seen.loc[small,metrics[1:]].eq('').all().all()
    seen[metrics]=seen[metrics].apply(pd.to_numeric)
    public=seen[~small]
    assert (public.I+public.Y+public.W==public.n).all() and public[metrics].notna().all().all()
    for r in pairs.itertuples():
        f=seen[(seen.panel==r.panel)&(seen.model==r.model)&(seen.block==r.block)]
        planned=8 if r.model=='q' else 6
        assert r.planned==planned and r.observed==f.n.sum()
        assert r.per_parent==(684 if r.panel=='B' else 4412 if r.block==2 else 4800)
        complete=set(f.groupby('seed').n.sum().loc[lambda x:x==r.per_parent].index)
        assert r.paired==len(complete) and r.unpaired==r.observed-r.paired*r.per_parent
        g=seed[(seed.panel==r.panel)&(seed.model==r.model)&(seed.block==r.block)]
        assert set(g.seed)==complete
        order=['seed','arm','cell']
        close(g.sort_values(order)[metrics],f[f.seed.isin(complete)].sort_values(order)[metrics])
    assert seen.n.sum()==read(O/'snapshot.json')['observed']+35296
    assert not seed.duplicated(keys+['seed']).any() and len(z)==192
    assert seed.n.sum()==sum(pairs.paired*pairs.per_parent) and seed.query("origin=='P1'").n.sum()==35296
    assert sum(pairs.query("block==2").eval("planned*per_parent"))==97200+35296
    assert sum(pairs.query("block==3").eval("planned*per_parent"))==142584
    assert (seed.Y+seed.I+seed.W==seed.n).all()
    for k in metrics:assert (seed[k].between(0,seed.n)&(seed[k]%1==0)).all()
    assert (seed.Y10<=seed.Y).all() and (seed.Y<=seed.Y20).all()
    assert (seed.Y<=seed.alias).all() and (seed.Y<=seed.filtered).all()
    close(seed.groupby(keys)[metrics].sum().sort_index(),z.set_index(keys)[metrics].sort_index())
    for row in z.itertuples():
        assert row.cell in (measure.P2 if row.block==2 else measure.P3)
        assert row.origin==('P1' if (row.block,row.panel,row.model)==(2,'A','q') else 'fresh')
    for row in seed.itertuples():
        assert row.seed in range(5116,5124 if row.model=='q' else 5122)
        assert row.n==(57 if row.panel=='B' else 303 if row.cell in ('TJ','TP') else 400)
    inv=csv('model_inventory')
    assert len(inv)==52 and not inv.duplicated(['model','arm','seed']).any()
    assert (inv['rank']==8).all() and (inv['update']==3000).all() and inv.parent_verified.all()
    c=csv('coverage')
    assert all((c[k]==c.expected-c.incomplete).all() for k in ['sealed','scored','released_in_aggregate'])
    assert (c.produced+c.reused==c.scored).all() and c.produced.sum()+c.incomplete.sum()==239784 and c.reused.sum()==35296
    assert c.incomplete.sum()==read(O/'snapshot.json')['missing']
    dims=['model','panel','block','arm','cell']
    close(c.set_index(dims).sort_index().scored,seen.groupby(dims).n.sum().sort_index())
    close(c.set_index(dims).sort_index().paired_analysis,z.set_index(dims).sort_index().n)
    assert (csv('selection')['count'].sum()==4102 and csv('selection').iloc[-1]['count']==57)
    rt=csv('runtime')
    assert (rt.returned==(rt.receipt!='unconfirmed_upper').astype(int)).all() and rt.query("stage=='production'").n.sum()==c.produced.sum() and rt.query("stage=='smoke'").n.sum()==1152
    close(rt.seconds.sum(),read(O/'elapsed.json')['disjoint_device_seconds'])
    return seed,z
def estimates(seed):
    contrasts=csv('contrasts');raw=csv('sensitivity');focal=csv('focal')
    assert len(focal)==14 and contrasts.draw.is_unique
    lookup={}
    for key,group in seed.groupby(['panel','model','arm','cell']):
        g=group.sort_values('seed')
        lookup[key]=g
    archive=np.load(O/'percentiles.npz',allow_pickle=False)
    assert set(archive.files)==set(contrasts.draw)
    raw={k:v.sort_values('seed') for k,v in raw.groupby('draw')}
    for r in contrasts.itertuples():
        name=r.contrast;k=r.metric
        def cell(a,h):
            g=lookup[r.panel,r.model,a,h]
            return g[k].to_numpy()*100/g.n.to_numpy()
        def effect(a,e):
            if e=='L':return cell(a,'TJ')-cell(a,'TP')
            if e=='K':return cell(a,'IN')-cell(a,'OUT')
            oo,no,on,nn,eo,en=[cell(a,h) for h in ['OO','NO','ON','NN','empty-O','empty-N']]
            d1=oo-no;d2=nn-on
            return dict(d_O=d1,d_N=d2,C=(d1+d2)/2,D=nn-on-no+oo,
                output_main=(on+nn-oo-no)/2,history_main=(no+nn-oo-on)/2,no_log_penalty=eo-en)[e]
        if name[:2] in ('S_','Z_'):x=cell(name[0],name[2:])
        elif name in ('ZIN-SOUT','ZTJ-STP'):
            a,b=name.split('-');x=cell('Z',a[1:])-cell('S',b[1:])
        elif name=='B':x=effect('S','C')-effect('Z','C')
        elif name.endswith('_gap'):x=effect('S',name[0])-effect('Z',name[0])
        else:x=effect(name[-1],name[:-2])
        if name in ('D_S','D_Z'):close(x,2*effect(name[-1],'C'))
        v=raw[r.draw];close(x,v.pp)
        n=len(x);assert n-1==r.df
        loo=[np.delete(x,i).mean() for i in range(n)];close(loo,v.loo)
        delta=x.mean()
        se=math.sqrt(sum((q-delta)**2 for q in x)/(n*(n-1)))
        flat=max(x)-min(x)<1e-11
        p=1 if flat else 2*student.cdf(-abs(delta)/se,n-1)
        h=0 if flat else se*student.isf(.025,n-1)
        flip=sum(abs(np.dot(s,x))>=abs(sum(x))-1e-9 for s in product([-1,1],repeat=n))/2**n
        close([r.pp,r.lo,r.hi,r.p,r.flip,r.loo_min,r.loo_max],[delta,delta-h,delta+h,p,flip,min(loo),max(loo)])
        assert r.positive==sum(x>1e-10) and r.negative==sum(x< -1e-10)
        b=archive[r.draw]
        assert b.shape==(2,10000) and np.isfinite(b).all() and np.all(b[:,1:]>=b[:,:-1])
        close([r.cross_lo,r.cluster_lo],.025*b[:,249]+.975*b[:,250])
        close([r.cross_hi,r.cluster_hi],.975*b[:,9749]+.025*b[:,9750])
    assert set(focal.draw)==set(contrasts.query("family!='descriptive'").draw)
    for r in focal.itertuples():
        q=contrasts[contrasts.draw==r.draw].iloc[0]
        for k in ['pp','lo','hi','cross_lo','cross_hi','p']:close(q[k],getattr(r,k))
    for fam,g in focal.groupby('family'):
        n=len(g);assert n==dict(external=4,architectures=6,schema=4)[fam]
        adj=0
        for i,r in enumerate(g.assign(input_p=np.where(g.complete==1,g.p,1.)).sort_values('input_p').itertuples()):
            adj=max(adj,min(1,r.input_p*(n-i)));close(r.holm,adj)
    print('Effects',len(contrasts),'and 14 Holm slots verified')
def transitions(seed):
    tr=csv('transitions');ch=csv('changes')
    mat=tr[[a+'_'+b for a in 'IWY' for b in 'IWY']].to_numpy().reshape(-1,3,3)
    close(mat.sum((1,2)),tr.n)
    for df in [tr,ch]:
        assert not df.duplicated(['panel','model','left','right','seed']+(['metric'] if df is ch else [])).any()
    close(ch.up+ch.down+ch.same,ch.n);close(ch.left_n-ch.right_n,ch.up-ch.down)
    for j,m in enumerate('IWY'):
        x=ch[ch.metric==m]
        close(x.right_n,mat[:,j,:].sum(1));close(x.left_n,mat[:,:,j].sum(1))
        close(x.up,mat[:,:,j].sum(1)-mat[:,j,j]);close(x.down,mat[:,j,:].sum(1)-mat[:,j,j])
    indexed=seed.assign(condition=seed.arm+seed.cell).set_index(['panel','model','seed','condition'])
    for side in ['left','right']:
        idx=pd.MultiIndex.from_frame(tr[['panel','model','seed',side]])
        z=indexed.loc[idx].reset_index()
        same=tr.n.to_numpy()==z.n.to_numpy()
        for j,m in enumerate('IWY'):
            close(z[m].to_numpy()[same],mat.sum(axis=1 if side=='left' else 2)[same,j])
    print('Paired transitions',len(tr))
def continuation():
    c=read(O/'continuation.json')
    assert c['dated']>read(O/'freeze2.json')['dated']
    assert digest(ROOT/'infer_shared.py')==c['code']['infer_shared.py']
    snapshot=read(O/'snapshot.json')
    assert snapshot['observed']==239784 and snapshot['missing']==0 and snapshot['shards']==c['final_shards']==30672
    pairs=csv('pairs')
    assert (pairs.planned==pairs.paired).all() and pairs.unpaired.sum()==0
    assert (csv('focal').complete==1).all()
    cells=csv('reconciliation')
    assert (cells.unchanged+cells.added==cells.total).all() and cells.unchanged.sum()==216356 and cells.added.sum()==23428
    assert set(cells.query('added>0').model)=={'q'}
    k=['model','block','panel']
    close(cells.set_index(k).sort_index().total,csv('coverage').query('produced>0').groupby(k).produced.sum().sort_index())
    rt=csv('runtime').query("receipt in ['shared','shared_delayed']")
    sh=csv('shared_checks')
    assert sh.holder_signals.sum()==0 and (sh.post_verified+sh.late_verified==1).all() and (sh.loc[sh.late_verified==1,'exit']!=0).all()
    assert sh.jobs_at_start.between(0,2).all() and (sh.sample_count>0).all()
    assert (sh.query('exit==0').min_free_mib>=24576).all()
    assert sh.query('exit==0').groupby('worker').holders.last().to_dict()==dict(W1=1,W2=1,W3=2,W4=2)
    assert rt.groupby('worker').n.sum().to_dict()==dict(W1=9912,W2=9960,W3=3088,W4=468)
    close(cells.groupby('block').added.sum(),rt.groupby('block').n.sum())
    assert rt.peak_bytes.max()<=c['allocator_gib']*2**30
    assert len(rt.attempt.unique())==len(sh)
    assert csv('determinism').query("stage=='production'").different.sum()==0
    print('Complete follow-up, shared execution and prior snapshot reconciliation verified')

def main():
    assert __debug__
    inventory();measure.tests();continuation()
    seed,z=totals();estimates(seed);transitions(seed)
    from paper import audit
    audit()
    print('PASS',read(O/'snapshot.json')['observed'],'new, 35296 reused, no online estimate')
if __name__=='__main__':main()
