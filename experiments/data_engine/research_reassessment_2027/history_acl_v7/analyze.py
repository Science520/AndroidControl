"""Seed, not decode, is the unit of inference. Only aggregate exports."""
from pathlib import Path
import numpy as np
import json
import pandas as pd
from scipy import stats
from design7 import *
W=Path(__file__).resolve().parent
Q=W/'private'
OLD=W.parent/'history_acl_v5/private'
P=W.parent/'history_acl_v6/private'
metrics=['M','wrong','extra','status','I','W','Y','A','wait']
def read(f):return json.loads(f.read_bytes())
def save(table,name):table.to_csv(W/(name+'.csv'),index=False,float_format='%.12g')
def interval(x):
    a=x.to_numpy(dtype=float)*100
    assert len(a) in [5,10] and np.isfinite(a).all()
    m=a.mean()
    se=stats.sem(a)
    d=se*stats.t.ppf(.975,len(a)-1)
    return dict(pp=float(m),lo=float(m-d),hi=float(m+d),p=float(2*stats.t.sf(abs(m)/se,len(a)-1) if se else (m==0)))
def decision(i,h,rate):
    a=i['pp']<0 and i['p']<.05 and rate<=.01
    b=h['lo']>-2
    message=('Joint omission criterion failed. Transfer to prose with the held-out key is unestablished.' if not a
             else 'Both criteria passed within the specified margin.' if b else 'The omission criterion passed. Preservation of complete-log agreement was not established.')
    if h['hi']<0:message+=' There was a measurable complete-log loss'+(' within the margin.' if b else '.')
    elif not b:message+=' The safety comparison was inconclusive.'
    return dict(omission=bool(a),preservation=bool(b),joint=bool(a and b),interpretation=message)
def load():
    data=[];initial={}
    for f in sorted(Q.glob('*-1/launch.json')):
        if f.parent.name=='probea0-1':continue
        assert read(f.parent/'audit.json')['success']
        for j,t in read(f)['tasks'].items():
            if not t['r']:continue
            if t['n']:
                init=read(f.parent/j/'fit.json')['init']
                assert initial.setdefault(t['seed'],init)==init
            x=pd.DataFrame(read(f.parent/j/'scores'))
            data.append(x.assign(seed=t['seed'],arm=t['c'],phase='train' if t['n'] else 'extra' if x.panel.iloc[0]=='R' else 'field'))
    assert len(initial)==10
    return pd.concat(data,ignore_index=True)
def olddata():
    out={}
    for f in P.glob('event*-1/launch.json'):
        for j,t in read(f)['tasks'].items():
            out[t['seed'],t['c']]=[r for r in read(f.parent/j/'scores') if r['panel']=='N' and r['cell'] in ['Teeb','Tkeb']]
    a=[]
    for s,c,f,h in read(OLD/'s.scores'):
        z=out[s,c]+[dict(r,cell='Tkab') for r in read(OLD/f) if r['cell']=='Tka']
        assert len(z)==562*3
        a.append(pd.DataFrame(z).assign(seed=s,arm=c))
    return pd.concat(a,ignore_index=True)[['seed','arm','cell','i','M']]
def analyze(x,historical):
    assert len(x)==195782 and x.groupby('phase').size().to_dict()==dict(extra=24930,field=25852,train=145000)
    keys=['phase','seed','arm','panel','cell']
    assert not x.duplicated(keys+['i']).any()
    counts=x.assign(n=1).groupby(keys)[['n']+metrics].sum().reset_index()
    assert (counts.n==counts.panel.map({'dev':16,'R':277,'N':562})).all()
    save(counts,'counts')
    g=x[x.panel=='dev'].copy()
    gate=g.assign(hit=g.click*g.Y).groupby(['seed','arm'])[['Y','I','hit','click']].sum().reset_index()
    assert len(gate)==30 and (gate.click>0).all()
    gate['pass_check']=(gate.I<=1)&(gate.Y>=18)&(gate.hit>=.30*gate.click)
    save(gate,'capability')
    detail=[];est={}
    def contrast(label,z):
        assert z.index.is_unique
        est[label]=interval(z)
        detail.extend(dict(contrast=label,seed=int(k),pp=float(v*100)) for k,v in z.items())
    a=x[x.phase=='extra']
    for outcome in ['extra','status','Y','I','M']:
        v=a.groupby(['seed','arm'])[outcome].mean().unstack()
        for arm in ['match','mismatch']:contrast('A_'+arm+'_'+outcome,v[arm]-v.complete)
    f=x[x.phase=='field']
    ix=['seed','arm','cell','i']
    rerun=f[f.cell.isin(BRIDGE[2:])][ix+['M']].merge(historical,on=ix,validate='1:1')
    assert len(rerun)==3372 and set(rerun.seed)=={5101}
    save(rerun.assign(changed=rerun.M_x!=rerun.M_y,n=1).groupby(['arm','cell'])[['n','M_x','M_y','changed']].sum().reset_index(),'batch')
    b=pd.concat([historical,f[f.cell.isin(MISSING)][ix+['M']]])
    assert len(b)==56200 and not b.duplicated(ix).any()
    save(b.groupby(ix[:3]).M.agg(['size','sum']).reset_index(),'field_counts')
    v=b.groupby(['seed','cell']).M.mean().unstack()
    contrast('B_interaction',(v.Teeb-v.Tkeb)-(v.Teab-v.Tkab))
    q=f[f.seed==5101].groupby('cell').M.mean()
    bridge=float(100*((q.Teeb-q.Tkeb)-(q.Teab-q.Tkab)))
    t=x[(x.phase=='train')&(x.panel=='R')].copy()
    t['group']=t.cell.str[0].mask(t.cell.str[3].isin(['r','q']),'reminder')
    joint=t[t.cell.isin(['Teep','Tkep'])]
    assert len(joint)==16620
    u=joint.groupby(['seed','arm']).M.mean().unstack()
    assert list(u.index)==list(range(5106,5116))
    contrast('joint_M',u.mixed-u.complete)
    for form in ['H','T','X']:
        for metric in metrics:
            v=t[t.group==form].groupby(['seed','arm'])[metric].mean().unstack()
            for ref in ('complete','type'):contrast(form+'_'+metric+'_'+ref,v.mixed-v[ref])
    for metric in metrics:
        v=t[t.cell.isin(REMIND+['Teeb','Tkeb','Teep','Tkep'])].groupby(['seed','arm','group'])[metric].mean().unstack(['arm','group'])
        contrast('mixed_minus_reminder_'+metric,v['mixed','T']-v['complete','reminder'])
        contrast('reminder_minus_control_'+metric,v['complete','reminder']-v['complete','T'])
    save(pd.DataFrame(detail),'seeds')
    save(pd.DataFrame(est).T.rename_axis('contrast').reset_index(),'contrasts')
    z=decision(est['joint_M'],est['H_Y_complete'],u.mixed.mean())
    z.update(mixed_M=float(u.mixed.mean()),bridge_pp=bridge,failed_checks=int((~gate.pass_check).sum()))
    return z,est,gate,joint,t,a,rerun
def report(z,est,gate,joint,t,a,rerun):
    def fmt(k):
        v=est[k]
        return '{pp:+.2f} pp [{lo:.2f}, {hi:.2f}], p={p:.4g}'.format(**v)
    def count(df,arm,k):
        v=df[df.arm==arm][k]
        return f'{v.sum():,}/{len(v):,}'
    control=count(joint,'complete','M');mix=count(joint,'mixed','M')
    ha=t[t.group=='H']
    text=f"""On the 277 previously studied episodes, joint prose and event omissions numbered {mix} with mixed training and {control} with full records. The paired change across ten seeds was {fmt('joint_M')}. Under complete records, agreement changed by {fmt('H_Y_complete')} ({count(ha,'mixed','Y')} versus {count(ha,'complete','Y')}). {z['interpretation']} We retained all runs, including {z['failed_checks']} failed small development checks out of 30.

After a technical interruption, four extra-field runs retained their first 144 replies in larger batches. Batch effects remain possible. In exploratory controls, the event interaction was {fmt('B_interaction')}. In the single repeated seed the within-run estimate was {z['bridge_pp']:.2f} pp. Across 3,372 repeated replies the omission indicator changed {int((rerun.M_x!=rerun.M_y).sum())} times. The earlier control, aligned and opposite continuations emitted the irrelevant status field in {count(a,'complete','status')}, {count(a,'match','status')} and {count(a,'mismatch','status')} replies respectively. These comparisons cannot establish schema learning. The mixed-minus-reminder omission contrast was {fmt('mixed_minus_reminder_M')}. Mixed versus type-only agreement under complete logs changed by {fmt('H_Y_type')}. All intervals condition on the selected screens."""
    (W/'decision.json').write_text(json.dumps(z,indent=2)+'\n')
    (W/'FINAL.md').write_text('# Mixed histories on panel R\n\n'+text+'\n\nSee counts.csv, seeds.csv, contrasts.csv and capability.csv. The v6 decision remains 0/4.\n')
    intro=r'''\paragraph{Prospective mixed-log comparison.}
We used ten further seeds and forked each at step 1,500. Every four-example update covered all key pairs. The three arms used complete, type-only or two records of each form at the example level. We retrained the control under this schedule. Both a paired two-sided reduction at .05 with at most 1\% omissions and a complete-log agreement lower 95\% limit above $-2$ pp were required. We checked capability on 16 development screens with two log keys. These checks were descriptive.

'''
    (W/'paper/vseven.tex').write_text(intro+text.replace(' event ',r' \evt{} ')+'\n')
    print(text)
if __name__=='__main__':
    assert (Q/'rescore.ok').read_text()=='195782'
    print('independent scores verified',flush=True)
    report(*analyze(load(),olddata()))
