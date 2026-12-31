"""Generate compact manuscript data and editable tables using public inputs only."""
from pathlib import Path
import json
import pandas as pd
ROOT=Path(__file__).resolve().parent
RUN='20261231T042431Z-1d1f'
P=ROOT.parent/'bhe_history_transfer_q400/results/20261230T160011Z-c8d4/paper_export'
O=ROOT/'results'/RUN
def read(d,name):return pd.read_csv(d/(name+'.csv'),keep_default_na=False)
def pack(x,cols=None):
    if cols:x=x[cols.split()]
    return json.loads(x.to_json(orient='split',index=False,double_precision=9))
def bundle():
    a=read(P,'summary')
    a=a[a.template.isin(['R','N','Q4','Q7'])]
    u=read(P,'selection')
    u=u[u.left.isin(['Q4','Q7'])&u.metric.isin(['I','Y'])]
    e=read(O,'contrasts')
    e=e[(e.test!='')|((e.kind=='format')&e['pop'].isin(['all','tap','named']))|(e.kind=='arm')&e.metric.isin(['Y','A','I'])|((e.kind=='selection')&e.left.isin(['Q4','IN'])&e.metric.isin(['I','Y']))]
    cols='run decoder pop kind left right arm metric pp lo hi boot_lo boot_hi pos neg tie'
    counts='run decoder template arm pop n Y A M E I W filtered status unknown truncated arg'
    r=read(P,'repair_pooled')
    runtime=read(O,'runtime')
    return dict(format='Rows follow columns within each table. Counts include every reply. Effects and intervals are percentage points.',
        runs=dict(P1=RUN,GR='20261230T100742Z-a21e',RN='20261230T160011Z-c8d4',V9='v9 Q2 adaptation panel'),
        observed_outcomes=0,eligibility=pack(read(P,'eligibility_by_tap_count')),history_counts=pack(a,counts),
        historical_selection=pack(u,cols),repair=pack(r[r.template.isin(['Q4','Q7'])]),
        original_named=pack(read(P,'original_transfer')),original_grammar=pack(read(P,'original_grammar')),
        controls=pack(read(O,'summary'),counts),effects=pack(e,cols),focal=pack(read(O,'focal')),
        lengths=pack(read(O,'lengths'),'template pop n length_mean delta_mean delta_min delta_max'),
        timing=pack(runtime),anchor_drift=pack(read(O,'anchor_suffix_drift').groupby('template')[['n','changed']].sum().reset_index()),
        identical_inputs=pack(read(O,'input_identity').groupby(['first','second'])[['screens','identical','same_input_trials','same_input_output_changes']].sum().reset_index()))
def latex_tables():
    a=read(P,'summary');b=read(O,'summary')
    f=read(O,'focal')
    line=r' \\'
    tables=[]
    def table(caption,label,spec,header,rows):
        tables.extend([r'\begin{table*}[t]',r'\centering\small',r'\setlength{\tabcolsep}{4pt}',r'\begin{tabular}{'+spec+'}',r'\toprule',header+line,r'\midrule',*rows,r'\bottomrule',r'\end{tabular}',r'\caption{'+caption+'}',r'\label{tab:ctrl-'+label+'}',r'\end{table*}',''])
    def rates(x):return ' & '.join(f'{y:.2f}' for y in x)
    rows=[]
    for run in ['V9','GR','P1']:
        for h in ['Q4','IN' if run=='P1' else 'Q7']:
            z=(b if run=='P1' else a)
            z=z[(z.run==run)&(z.template==h)&(z.decoder=='F')].set_index(['arm','pop'])
            for arm in 'SZ':
                rows.append(f'{run} & {h} & {arm} & '+rates([z.loc[(arm,p),'I_pct'] for p in ['all','named','rest','tap','other']]) +line)
        rows.append(r'\midrule')
    table(r'Invalid free replies (\%) on the full panel, the eligible subset, its complement, all histories with taps and other histories with taps. Each episode has eight parents per arm. V9, GR and P1 are separate evaluations.','selection','lllrrrrr','Run & Format & Arm & All 400 & Named 41 & Rest 359 & Tap 303 & Other 262',rows[:-1])
    rows=[]
    for pop,modes in [('named',['R','Q4','TJ','TP','N']),('tap',['R','Q4','TJ','TP']),('all',['R','IN','OUT'])]:
        for h in modes:
            for arm in 'SZ':
                x=b[(b['pop']==pop)&(b.template==h)&(b.arm==arm)].iloc[0]
                rows.append(f"{pop.title()} & {h} & {arm} & {int(x.n):,} & "+rates([x[k+'_pct'] for k in ['M','E','status','I','A','Y','filtered']])+line)
        rows.append(r'\midrule')
    table(r'P1 rates (\%) by matched population. M is omission, E surplus, Key an exact top-level status key, I invalidity, A operation agreement and Y strict full agreement. Filter removes surplus only. S is Sham and Z is BHE. The denominator is replies.','rates','lllrrrrrrrr',r'Group & Prompt & Arm & $n$ & M & E & Key & I & A & Y & Filter',rows[:-1])
    rows=[]
    for r in f.itertuples():
        sym=r.test[0];key='$'+sym+'_{S}'+('-'+sym+'_{Z}' if '-' in r.test else '')+'$'
        p=f'{r.p:.5g}' if r.p!='' else 'undef.'
        rows.append(f'{key} & {r.pp:+.2f} & [{r.lo:.2f}, {r.hi:.2f}] & [{r.boot_lo:.2f}, {r.boot_hi:.2f}] & {p} & {r.holm:.5g} & {r.pos}/{r.neg}/{r.tie}'+line)
    table(r'P1 focal effects (pp). $L$ compares TJ minus TP omissions on 303 episodes. $K$ compares IN minus OUT surplus on 400. Interactions subtract BHE from Sham. Intervals use paired $t_7$ and a crossed bootstrap. Signs count positive, negative and tied seeds.','effects','lrrrrrr',r'Effect & Mean & 95\% seed CI & 95\% crossed & $p$ & Holm & Signs',rows)
    return '\n'.join(tables)
if __name__=='__main__':
    (ROOT/'paper_summary.json').write_text(json.dumps(bundle(),ensure_ascii=True,separators=(',',':'),allow_nan=False)+'\n')
    (O/'tables.tex').write_text(latex_tables())
