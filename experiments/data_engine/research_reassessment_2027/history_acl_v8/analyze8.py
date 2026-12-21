"""All stage summaries use complete seed pairs, fixed denominators and no item-level exports."""
import numpy as np, pandas as pd, itertools,json,sys
from scipy.stats import t,beta
from pathlib import Path
W=Path(__file__).resolve().parent;Q=W/'private';J=W.parent/'history_acl_v7'
def read(f):return json.loads(f.read_bytes())
def save(f,rows):pd.DataFrame(rows).to_csv(W/f,index=False,lineterminator='\n',float_format='%.10g')
def paired(z):
    v=np.asarray(z,dtype=float)*100
    assert len(v) in (5,10) and np.isfinite(v).all()
    m=v.mean();se=v.std(ddof=1)/np.sqrt(len(v));h=t.ppf(.975,len(v)-1)*se
    p=2*t.sf(abs(m)/se,len(v)-1) if se else float(m==0)
    flips=np.array(list(itertools.product([-1,1],repeat=len(v))))@v/len(v)
    return dict(pp=float(m),lo=float(m-h),hi=float(m+h),median=float(np.median(v)),p=float(p),sign=float(np.mean(abs(flips)>=abs(m)-1e-10)))
def holm(est,keys):
    ceiling=0.
    for n,k in enumerate(sorted(keys,key=lambda k:est[k]['p'])):
        ceiling=max(ceiling,min(1.,(len(keys)-n)*est[k]['p']))
        est[k]['holm']=ceiling
def crossed(x,seed=81221):
    out={};groups=read(Q/'R.groups')
    rng=np.random.default_rng(seed)
    for label,keys in [('episode',np.arange(x.shape[1])),('template',[groups[i][1] for i in x.columns]),('apps',[json.dumps(groups[i][0]) for i in x.columns])]:
        u,ix=np.unique(keys,return_inverse=True);c=np.eye(len(u))[ix];n=len(x)
        values=[]
        for _ in range(20):
            w=rng.multinomial(n,np.ones(n)/n,1000)/n
            a=rng.multinomial(len(u),np.ones(len(u))/len(u),1000)
            values.extend(100*np.einsum('ij,ij->i',w@(x.values@c),a)/(a@c.sum(0)))
        out[label+'_lo'],out[label+'_hi']=map(float,np.quantile(values,[.025,.975]))
    return out
def collect(stage,paths):
    data=[]
    for name in paths:
        d=Q/name
        assert read(d/'audit.json')['success']
        for j,u in read(d/'launch.json')['tasks'].items():
            if not u['r']:continue
            f=d/j
            v=pd.DataFrame(read(f/'scores'))
            assert len(v)==u['r']
            data.append(v.assign(seed=u['seed'],arm=u['c']))
    x=pd.concat(data,ignore_index=True)
    group=['seed','arm','panel','cell']
    assert not x.duplicated(group+['i']).any()
    metrics='n M Y W I A wrong wait free extra status tokens free_extra'.split()
    x=x.assign(n=1,free_extra=x.free*x.extra)
    assert (x.I+x.Y+x.W==1).all()
    for tag,ext in [('counts',[]),('gating',['shown'])]:
        save(stage+'_'+tag+'.csv',x.groupby(group+ext)[metrics].sum().reset_index())
    return x
def summarize(stage,x):
    est={};detail=[]
    def mat(a,cells,k):
        df=x[(x.arm==a)&x.cell.isin(cells)]
        return df.pivot_table(index='seed',columns='i',values=k,aggfunc='mean')
    def rate(a,cells,k):
        return x[(x.arm==a)&x.cell.isin(cells)].groupby(['seed','cell'])[k].mean().unstack()[cells].mean(1)
    def add(name,z):
        if isinstance(z,pd.DataFrame):
            assert not z.isna().values.any()
            est[name]={**paired(z.mean(1)),**crossed(z)}
            z=z.mean(1)
        else:est[name]=paired(z)
        detail.extend(dict(test=name,seed=int(i),pp=float(v)*100)for i,v in z.items())
        return est[name]
    def fmt(name):
        r=est[name]
        return '{pp:+.2f} pp [{lo:.2f}, {hi:.2f}], p={p:.5g}, sign={sign:.5g}'.format(**r)+((', Holm=%.5g'%r['holm']) if 'holm' in r else '')
    def write():
        save(stage+'_paired.csv',[dict(test=k,**v) for k,v in est.items()]);save(stage+'_seeds.csv',detail)
    if stage=='B':
        assert len(x)==63560 and len(x.seed.unique())==10
        v=pd.read_csv(J/'counts.csv')
        v=v[(v.phase=='train')&(v.panel=='R')]
        def previous(a,cs,k):
            t=v[(v.arm==a)&v.cell.isin(cs)]
            return t.groupby('seed')[k].sum()/t.groupby('seed').n.sum()
        lines=['# Stage B on reused panel R','All contrasts below were fixed before this exploratory evaluation. Intervals pair ten seeds. Zero-count bounds assume independent replies and do not account for repeated screens.','']
        result={}
        for c,k in [('B1','M'),('B2','M'),('B4','extra'),('B5','extra')]:
            a=mat('mixed',[c],k);b=mat('complete',[c],k)
            add(c,a-b)
            n=a.size;h=int(a.values.sum());u=1 if h==n else beta.ppf(.95,h+1,n-h)
            lines.append(f"- {c} {k}, mixed {h}/{n}, reference upper 95% {100*u:.3f}%, complete {int(b.values.sum())}/{n}, change {fmt(c)}.")
            if k=='M':
                r=a.values.mean();ctrl=b.values.mean()
                result[c]=dict(mixed=float(r),control=float(ctrl),transfer=bool(r<=.01 and ctrl>0),specific=bool(ctrl>0 and r>=.5*ctrl))
        for arm in ['complete','type','mixed']:
            for tag,cs in [('H',['Heeb','Hkeb','Heep','Hkep','Haab','Hkab']),('matched',['Heeb'])]:
                key='B3_'+arm+'_'+tag
                add(key,rate(arm,['B3'],'Y')-previous(arm,cs,'Y'))
                lines.append(f'- B3 {arm} agreement versus earlier {tag} cells, {fmt(key)}.')
        for prefix in ['g','l']:
            for k in ('M','Y','extra'):
                cs=[prefix+str(i) for i in range(4)]
                name=prefix+'_'+k
                base=rate('complete',cs,k)
                add(name,base-previous('mixed',['Teeb','Tkeb','Teep','Tkep'],k))
                lines.append(f'- {"Finite grammar" if prefix=="g" else "Explicit instruction"} {k} rate {100*base.mean():.2f}%, baseline minus v7 mixed {fmt(name)}.')
        yes=all(z['transfer'] and not z['specific'] for z in result.values())
        interpretation='Both deletion probes meet the transfer criterion.' if yes else 'The joint deletion transfer criterion is not supported.'
        for c,z in result.items():
            if z['specific']:interpretation+=f' {c} retains at least half the control rate.'
        lines+=['',interpretation,'','Only 272 screens permit partial deletion. The grammar restricts coordinates to hundredths and strings to observed training values. It imposes a closed vocabulary. Comparisons to earlier runs also change batching.']
        (W/'STAGE_B.md').write_text('\n'.join(lines)+'\n')
        (W/'B_decision.json').write_text(json.dumps(result,indent=2)+'\n')
        write();return
    rep=stage=='D'
    assert len(x)==3351*(15 if rep else 50)
    dev=x[x.panel=='dev'].copy()
    cap=dev.assign(hit=dev.click*dev.Y).groupby(['seed','arm'])[['I','Y','hit','click']].sum().reset_index()
    cap['passed']=(cap.I<=1)&(cap.Y>=18)&(cap.hit>=.3*cap.click)
    save(stage+'_capability.csv',cap)
    x=x[x.panel=='R']
    H=['Q1','Q2'];T=['Q3','Q4','Q5'];X=['Q6','Q7']
    lines=['# '+('Non-Qwen replication' if rep else 'Coverage factorial on R'),'All estimates are conditional on reused GUIOdyssey episodes. Seed intervals are paired and two-sided.','']
    def diff(name,a,c,k,r=1.):
        return add(name,mat(a,c,k)-r*mat('complete',c,k))
    flags={}
    if not rep:
        diff('1a','insertion',['Q6'],'extra')
        diff('1b','insertion',T[:2],'M',.5)
    diff('1c','deletion',X,'extra',.5)
    if rep:diff('1a_both','both',['Q6'],'extra')
    first=list(est);holm(est,first)
    second=[]
    for i in range(8,12):
        key='2_Q'+str(i);second.append(key)
        diff(key,'both',['Q'+str(i)],'extra' if i<=9 else 'M',.5)
    holm(est,second)
    for key in first+second:
        v=est[key]
        flags[key]=('positive' if v['lo']>0 else 'negative' if v['hi']<0 else 'inconclusive') if v['holm']<.05 else 'inconclusive'
        lines.append(f"- {key} {fmt(key)}. Direction {flags[key]}.")
    for a in (['deletion','both'] if rep else ['insertion','both','sham']):
        k='3_'+a;r=diff(k,a,H,'Y')
        flags[k]=('pass' if r['template_lo']>-1.25 else 'uncertain') if r['lo']>-1.25 else 'loss beyond margin' if r['hi']<=-1.25 else 'inconclusive'
        lines.append(f"- {k} {fmt(k)}. Template interval [{r['template_lo']:.2f}, {r['template_hi']:.2f}]. Preservation {flags[k]}.")
    if not rep:
        flags['sham_confounded']=False
        for label,c,m in [('del',T,'M'),('ins',X,'extra')]:
            z=diff('sham_'+label,'sham',c,m)
            half=diff('half_'+label,'sham',c,m,.5)
            if half['pp']<=0 and z['hi']<0:flags['sham_confounded']=True
            lines.append('- Sham change '+label+' '+fmt('sham_'+label)+'.')
        flags['coverage']=bool(flags['1a']=='negative' and flags['1b']==flags['1c']=='positive' and not flags['sham_confounded'])
        flags['transfer']=bool(all(flags[k]=='negative' for k in second) and not flags['sham_confounded'])
    flags['dose_sensitive']=bool(rate('both',T[:2],'M').mean()>.01 and rate('deletion',T[:2],'M').mean()<=.01)
    flags['control_omits']=bool(rate('complete',T,'M').mean()>0)
    flags['deletion_at_most_one_percent']=bool(rate('deletion',T,'M').mean()<=.01)
    flags['failed_capabilities']=int(sum(~cap.passed))
    flags['preservation']=all(v=='pass' for k,v in flags.items() if k.startswith('3_'))
    summary=[]
    for a in sorted(x.arm.unique()):
        for tag,cs in [('H',H),('T',T),('X',X)]+[(c,[c]) for c in C_LABELS]:
            sub=x[(x.arm==a)&x.cell.isin(cs)]
            row=dict(arm=a,condition=tag,n=len(sub),free=int(sub.free.sum()),free_extra=int(sub.free_extra.sum()),mean_tokens=float(sub.tokens.mean()))
            for k in ['M','Y','extra','status','wrong','I','A','wait']:
                rates=rate(a,cs,k)
                row[k]=int(sub[k].sum());row[k+'_median']=float(rates.median())
            summary.append(row)
    save(stage+'_summary.csv',summary)
    lines+=['','Family 1 uses the trained corruption contrasts. Family 2 reports each held-out error minus half its control. A nonsignificant test does not establish absence of transfer. The preservation rule uses the lower confidence endpoint, independently of a two-sided test against zero.','',json.dumps(flags,indent=2)]
    if flags.get('sham_confounded'):lines.append('Generic augmentation confounds interpretation. No corruption-specific attribution.')
    if flags['dose_sensitive']:lines.append('The combined arm shows dose sensitivity.')
    (W/('REPLICATION.md' if rep else 'REPORT8.md')).write_text('\n'.join(lines)+'\n')
    (W/('decisionD.json' if rep else 'decision8.json')).write_text(json.dumps(flags,indent=2)+'\n')
    write()
C_LABELS=['Q'+str(i) for i in range(1,13)]
if __name__=='__main__':
    stage=sys.argv[1]
    x=collect(stage,sys.argv[2:]);print('aggregation',stage,len(x),flush=True)
    summarize(stage,x);print('analysis complete',stage,flush=True)
