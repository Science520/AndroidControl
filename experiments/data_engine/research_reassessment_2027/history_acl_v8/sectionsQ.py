"""Secondary estimates. Results cannot replace the Q tests."""
from analyze8 import paired, np, pd, read, Q, J
def partial(x,save,lines):
    idx=sorted(x[x.cell=='Q10'].i.unique())
    assert len(idx)==230
    sub=x[x.i.isin(idx)&x.cell.isin(['Q3','Q10'])]
    rates=sub.groupby(['seed','arm','cell']).M.mean().unstack(['arm','cell'])
    rng=np.random.default_rng(82122)
    draw=rng.integers(0,10,(20000,10))
    results=[]
    def ratio(a,b,key):
        p=a.to_numpy()[draw].mean(1)
        q=b.to_numpy()[draw].mean(1)
        u=q>0
        lo,hi=np.quantile(p[u]/q[u],[.025,.975]) if u.any() else (None,None)
        return {key:a.mean()/b.mean() if b.mean()>0 else None,key+'_lo':lo,key+'_hi':hi,key+'_undefined':int((~u).sum())}
    ref=rates['complete','Q10']
    ok=bool(ref.mean()>=.01-1e-12 and (ref>0).sum()>=7)
    lines.extend(['','## Partial deletion','',f'Control omissions in {int((ref>0).sum())}/10 seeds at {ref.mean()*100:.3f}% on 230 eligible screens. Informative under the locked rule = {ok}. Ratios condition on a nonzero denominator in paired seed resampling.'])
    for a in sorted(x.arm.unique()):
        p,f=rates[a,'Q10'],rates[a,'Q3']
        results.append(dict(arm=a,partial=p.mean(),full=f.mean(),**paired(p-f),**ratio(p,ref,'relative_to_control'),**ratio(p,f,'relative_to_full')))
    save('C_partial.csv',results)
    return ok
def secondary(x,save,lines):
    q=x[x.panel=='Q']
    g=read(Q/'Q.groups')
    ids=[i for i,v in enumerate(g) if v[2]]
    assert len(ids)==25 and all(g[i][0]!=['unknown'] for i in ids)
    sub=q[q.i.isin(ids)]
    by=['seed','arm','cell']
    save('C_unseen.csv',sub.assign(n=1).groupby(by)[['n','M','extra','Y','I','A','status']].sum().reset_index())
    lines+=['','## Secondary panels','','The app proxy identifies 25 screens with no training app match. Unknown apps are excluded from this slice. The legacy R controls use v7 batches. Only the two stated conditions are compared.']
    v=pd.read_csv(J/'counts.csv')
    v=v[(v.phase=='train')&(v.panel=='R')&v.arm.isin(['complete','mixed'])].copy()
    v['arm']=v.arm.replace({'mixed':'deletion'})
    r=x[x.panel=='R']
    rows=[]
    for c,old,k in [('Q3','Teeb','M'),('Q7','Xaab','extra')]:
        def mat(d):return d[d.cell==c].groupby(['seed','arm'])[k].mean().unstack()
        b=v[v.cell==old]
        assert len(b)==20 and (b.n==277).all()
        legacy=b.assign(rate=b[k]/b.n).pivot(index='seed',columns='arm',values='rate')
        mats={'Q':mat(q),'R':mat(r).join(legacy),'Q_app':mat(sub)}
        for a in ['insertion','both','sham','deletion']:
            signs=[]
            for panel,m in mats.items():
                assert m.shape==(10,5)
                z=paired(m[a]-m.complete)
                signs.append(np.sign(round(z['pp'],10)))
                rows.append(dict(cell=c,metric=k,arm=a,panel=panel,rate=m[a].mean(),control=m.complete.mean(),**z))
            label='undetermined' if 0 in signs[:2] else 'consistent' if signs[0]==signs[1] else 'panel-dependent'
            lines.append(f'- {c} {k}, {a} minus complete on Q and R, {rows[-3]["pp"]:+.2f} and {rows[-2]["pp"]:+.2f} pp, {label}.')
    save('C_secondary.csv',rows)
