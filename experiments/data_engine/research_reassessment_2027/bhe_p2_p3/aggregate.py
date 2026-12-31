"""Run on the private site only after both commitment and independent scoring checks."""
from study import *
from formats import *
from contrasts import formulas,comparisons,stats,weights,holm,family,tests
import numpy as np,pandas as pd
from collections import defaultdict,Counter
MET='I W Y A M E filtered cap malformed conflict spelling mixed status unknown alias history_key undeclared_old undeclared_new Y10 Y20'.split()
SNAP=Path(os.environ['SNAPSHOT'])
O=Path(os.environ['OUTPUT_DIR'])
O.mkdir(exist_ok=True,parents=True)
def save(name,records):
    d=pd.DataFrame(records)
    assert len(d) and not d.isna().any().any(),name
    put(O/(name+'.csv'),d.to_csv(index=False,float_format='%.12g',lineterminator='\n'))
def generate():
    for f,h in read(SNAP/'scores.seal').items():assert digest(SNAP/f)==h
    cases=read(D/'cases');refs=read(D/'references');group=read(D/'group')
    data=pd.concat([pd.read_json(SNAP/f,lines=True,dtype=False) for f in ('scores.jsonl','reused.jsonl')],ignore_index=True)
    assert len(data)==read(SNAP/'observed')['n']+35296 and not data.duplicated(['model','panel','arm','seed','cell','i']).any()
    records=defaultdict(list);draws={}
    observed_keys=['panel','model','block','arm','cell','seed']
    observed=data.groupby(observed_keys)[MET].sum()
    observed['n']=data.groupby(observed_keys).size()
    # Keep per-parent full cell counts and aggregate partial cells without publishing case identities.
    save('all_observed',observed.reset_index().to_dict('records'))
    for p,xs in cases.items():
        taps=np.array(list(map(tap,xs)));count=len(xs)
        keys=[fields(x['history']) for x in xs];truth=[fields([refs[p][x['source_id']]]) for x in xs]
        subsets=dict(all=np.ones(count,bool),tap=taps,no_tap=~taps,reference_argument=list(map(bool,truth)),
                     shared=[bool(a&b) for a,b in zip(keys,truth)],multi=[sum(a['action'] in TAPS for a in x['history'])>1 for x in xs])
        for k in MAP:subsets['history_'+k]=[k in a for a in keys]
        if p=='B':subsets.update(normalized_disjoint=read(D/'normalized_disjoint'),source_disjoint=group['disjoint'])
        for label,mask in subsets.items():
            records['subsets'].append(dict(panel=p,subset=label,n=sum(mask),released=int(sum(mask)>=10)))
        for m in MODELS:
            log('aggregate',m,p)
            for block in (2,3):
                store={};base=[]
                matched=data[(data.model==m)&(data.panel==p)&(data.block==block)]
                size=12*len(xs) if block==3 else 8*len(xs)+4*int(taps.sum())
                count_by_seed=matched.groupby('seed').size()
                used=[s for s in seeds(m) if count_by_seed.get(s,0)==size]
                n=len(used)
                assert 2<=n<=len(seeds(m))
                records['pairs'].append(dict(panel=p,model=m,block=block,planned=len(seeds(m)),paired=n,per_parent=size,observed=len(matched),unpaired=len(matched)-size*n))
                meta=dict(panel=p,model=m,block=block,origin='P1' if (block,m,p)==(2,'q','A') else 'fresh')
                for a in 'SZ':
                    for h in (P2 if block==2 else P3):
                        pop='tap' if h in ('TJ','TP') else 'all'
                        ids=np.where(subsets[pop])[0]
                        frame=matched[(matched.cell==h)&(matched.arm==a)&matched.seed.isin(used)].sort_values(['seed','i'])
                        assert np.array_equal(frame.i,np.tile(ids,n)) and np.array_equal(frame.seed,np.repeat(used,len(ids)))
                        matrix=np.zeros((n,count,len(MET)),dtype=np.int8)
                        matrix[:,ids]=frame[MET].to_numpy().reshape(n,len(ids),len(MET))
                        store[a,h]={k:matrix[:,:,j] for j,k in enumerate(MET)}
                        cell=dict(meta,arm=a,cell=h)
                        for j,s in enumerate(used):
                            records['per_seed'].append(dict(cell,seed=s,n=len(ids),**dict(zip(MET,matrix[j].sum(0)))))
                        summary=dict(cell,n=n*len(ids),**dict(zip(MET,matrix.sum((0,1)))))
                        records['summary'].append(summary)
                        if block==3:
                            records['factorial_cells'].append(dict(summary,anchor=int(h.startswith('empty'))))
                            records['spelling_errors'].append(dict(summary,strict_minus_alias=summary['Y']-summary['alias']))
                        for sub,mask in subsets.items():
                            ix=np.intersect1d(np.where(mask)[0],ids)
                            if len(ix)<10:continue
                            records['subgroups'].append(dict(cell,subset=sub,n=len(ix)*n,**dict(zip(MET,matrix[:,ix].sum((0,1))))))
                        for k in (['Y','M','E'] if block==2 else ['Y','I','A','alias']):
                            base.append((meta,a+'_'+h,k,pop,{(a,h):1}))
                for name,k,pop,coefs in formulas(block):
                    base.append((meta,name,k,pop,coefs))
                    if block==3 and k=='Y':
                        for other in ['alias','I','A']:base.append((meta,name,other,pop,coefs))
                for u,v in comparisons(block):
                    pop='tap' if any(h in ['TJ','TP'] for _,h in (u,v)) else 'all'
                    ids=np.where(subsets[pop])[0]
                    key=dict(meta,left=''.join(u),right=''.join(v),population=pop)
                    for j,s in enumerate(used):
                        x,y=store[u],store[v]
                        changes={}
                        for i in 'IWY':
                            for k in 'IWY':
                                changes[i+'_'+k]=int((y[i][j,ids]*x[k][j,ids]).sum())
                        assert sum(changes.values())==len(ids)
                        records['transitions'].append(dict(key,seed=s,n=len(ids),**changes))
                        for k in MET:
                            l=x[k][j,ids];r=y[k][j,ids]
                            records['changes'].append(dict(key,seed=s,n=len(ids),metric=k,left_n=l.sum(),right_n=r.sum(),
                                 up=(l>r).sum(),down=(l<r).sum(),same=(l==r).sum()))
                for sub in ['tap','all']:
                    ids=np.where(subsets[sub])[0]
                    entries=[r for r in base if r[3]==sub]
                    if not entries:
                        assert block==3 and sub=="tap"
                        continue
                    stack=np.stack([sum(c*store[ah][k][:,ids] for ah,c in coeffs.items()) for _,_,k,_,coeffs in entries],axis=-1)
                    estimates=stack.mean(1)*100
                    boot=[]
                    for cluster in [False,True]:
                        sw,ew=weights(p,m,group[p],taps,ids,cluster)
                        if n!=len(seeds(m)):
                            rng=np.random.default_rng(231231+list(MODELS).index(m)+10*int(p=='B'))
                            sw=rng.multinomial(n,np.full(n,1/n),size=len(ew))/n
                        out=np.zeros((len(ew),len(entries)))
                        for j in range(n):out+=(ew@stack[j].astype(float))*sw[:,j,None]
                        boot.append(np.sort(out*100,axis=0))
                    for j,(meta,name,k,_,coeffs) in enumerate(entries):
                        x=estimates[:,j];test=family(m,p,name) if k in ('Y','E','M') else ''
                        slug=f'{p}_{m}_{meta["block"]}_{name}_{k}'
                        assert slug not in draws,slug
                        draws[slug]=np.stack([b[:,j] for b in boot])
                        intervals=np.percentile(draws[slug],[2.5,97.5],axis=1)
                        rec=dict(meta,contrast=name,metric=k,population=sub,episodes=len(ids),complete=int(n==len(seeds(m))),**stats(x),cross_lo=intervals[0,0],cross_hi=intervals[1,0],cluster_lo=intervals[0,1],cluster_hi=intervals[1,1],family=test or 'descriptive',draw=slug)
                        records['contrasts'].append(rec)
                        for j0,s in enumerate(used):
                            records['sensitivity'].append(dict(draw=slug,seed=s,pp=x[j0],loo=np.delete(x,j0).mean()))
                        if meta['block']==3:records['schema_effects'].append(rec)
                        if test:records['focal'].append(dict(rec))
    assert len(records['focal'])==len(tests())==14
    for fam in ('external','architectures','schema'):
        subset=[x for x in records['focal'] if x['family']==fam]
        for x,adj in zip(subset,holm([x['p'] if x['complete'] else 1. for x in subset])):
            x['holm']=adj
            records['corrections'].append(dict(draw=x['draw'],family=fam,slots=len(subset),p=x['p'],input_p=x['p'] if x['complete'] else 1.,holm=adj))
    for name,rs in records.items():save(name,rs)
    np.savez_compressed(O/'percentiles.npz',**draws)
    save('anchor_drift',read(SNAP/'anchors'))
if __name__=='__main__':generate()
