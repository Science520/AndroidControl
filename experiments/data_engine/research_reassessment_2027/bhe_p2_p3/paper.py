"""CPU regeneration of compact evidence, editable tables and bilingual results."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from plot import O,ROOT,NAMES,figure_data
def load(name):return pd.read_csv(O/(name+'.csv'),keep_default_na=False)
def jsonfile(name):return json.loads((O/(name+'.json')).read_bytes())
def render():
    c=load('contrasts');z=load('summary');f=load('focal');pair=load('pairs')
    t=load('runtime');sel=load('selection')
    sn=jsonfile('snapshot');snap=sn['observed'];missing=sn['missing']
    qcounts=pair[pair.model=='q'].set_index(['panel','block']).paired
    a,b,b3=[int(qcounts[k]) for k in [('A',3),('B',2),('B',3)]]
    def row(p,m,name,metric='Y'):
        r=c[(c.panel==p)&(c.model==m)&(c.contrast==name)&(c.metric==metric)]
        assert len(r)==1
        return r.iloc[0]
    def val(p,m,name,metric='Y'):return row(p,m,name,metric).pp
    def cell(p,m,arm,h):
        return z[(z.panel==p)&(z.model==m)&(z.arm==arm)&(z.cell==h)].iloc[0]
    def mismatch(p,m,arm,k):
        r=[cell(p,m,arm,h) for h in ['NO','ON']]
        return 100*sum(v[k] for v in r)/sum(v.n for v in r)
    def num(x):return f'{x:.2f}'
    def tex(rows,title,head,align,tag):
        return '\n'.join([r'\begin{table*}[t]',r'\centering\small',r'\setlength{\tabcolsep}{3pt}',r'\begin{tabular}{'+align+'}',r'\toprule',head+r' \\',r'\midrule']+
                       [' & '.join(map(str,r))+r' \\' for r in rows]+[r'\bottomrule',r'\end{tabular}',r'\caption{'+title+'}',r'\label{tab:p23-'+tag+'}',r'\end{table*}',''])
    def ci(l,h):return f'[{l:.2f}, {h:.2f}]'
    rows=[];schema=[];p2=[];alias=[]
    for r in f.itertuples():
        rows.append([r.panel,NAMES[r.model],r.contrast.replace('_',r'\_'),r.df+1,r.episodes,num(r.pp),ci(r.lo,r.hi),ci(r.cross_lo,r.cross_hi),f'{r.holm:.4f}' if r.complete else 'n/a'])
    tab=tex(rows,'Planned tests in percentage points. Intervals condition on parents or resample parents and episodes. Incomplete tests are descriptive and use one in Holm adjustment. Panel A is AndroidControl and B is GUIOdyssey.','Panel & Model & Effect & Pairs & Cases & Est. & Seed 95\\% & Crossed 95\\% & Holm $p$','lllrrrrrr','focal')
    for p in 'AB':
        for m in 'qget':
            for arm in 'SZ':
                sm=[p,NAMES[m],arm,row(p,m,'C_'+arm).df+1]+[num(val(p,m,arm+'_'+h)) for h in ['OO','NO','ON','NN']]+[num(val(p,m,k+'_'+arm)) for k in ['d_O','d_N','C','no_log_penalty']]
                schema.append(sm)
                p2.append([p,NAMES[m],arm,row(p,m,'L_'+arm,'M').df+1]+[num(val(p,m,arm+'_'+h,k)) for h,k in [('TJ','M'),('TP','M'),('IN','E'),('OUT','E')]]+[num(val(p,m,k+'_'+arm,j)) for k,j in [('L','M'),('K','E')]])
                alias.append(dict(panel=p,model=m,arm=arm,**{k:mismatch(p,m,arm,k) for k in ('Y','alias','A','I','spelling','history_key')}))
    tab+=tex(p2,'Missing fields on tap histories (TJ, TP) and surplus fields over all histories (IN, OUT), in percent. L and K are differences in points. Qwen A reuses P1. S is Sham, Z is BHE.','Panel & Model & Arm & Pairs & TJ & TP & IN & OUT & $L$ & $K$','lllrrrrrrr','format')
    tab+=tex(schema,'Strict agreement in percent. O and N in a cell name refer to the history and then the requested output. Differences are in points. Empty is the original minus renamed no-log control.','Panel & Model & Arm & Pairs & OO & NO & ON & NN & $d_O$ & $d_N$ & $C$ & Empty','lllrrrrrrrrr','schema')
    draws=c[c.contrast.str.contains('^(?:C_|D_|d_O_|d_N_|B$|L_|K_|output_main|history_main|no_log_penalty|ZIN-|ZTJ-)') | ((c.metric=='Y') & (c.block==3))]
    obj=dict(snapshot=sn,units='integer trials and percentage points',labels=NAMES,
        populations=dict(A=400,A_tap=303,B=57,B_tap=57),eligibility=sel.to_dict('records'),pairs=pair.to_dict('records'),
        cells=z.to_dict('records'),focal=f.to_dict('records'),estimates=draws.to_dict('records'),mismatch_percent=alias,
        online=jsonfile('online/feasibility'),runtime=jsonfile('elapsed'),limitations=['B underpowered','No observed feedback','GLM and Gemma agreement gate failed','UI-TARS shares Qwen ancestry','Incomplete Qwen tests reserved at one'])
    summary=json.dumps(obj,allow_nan=False,separators=(',',':'),sort_keys=True)+'\n'
    g=f[(f.model=='g')&(f.contrast=='K_gap')].iloc[0]
    u=f[(f.model=='t')&(f.contrast=='L_gap')].iloc[0]
    def qq(p,k):return num(val(p,'q',k))
    prose=f"""# Results for the partial offline release

The snapshot contains {snap:,} of 239,784 new replies, with {missing:,} missing, plus 35,296 P1 observations. The three non-Qwen models each completed 63,480 replies. Qwen contributes {snap-190440:,} fresh replies. Paired analyses use only parents with both arms and the entire model, panel and block grid. This leaves {a}/8 Qwen parents for P3 A, {b}/8 for P2 B and {b3}/8 for P3 B. The 400-screen Qwen P2 reference has all eight parents. The {pair.unpaired.sum():,} replies outside complete blocks are in the observed-count tables. The interrupted-run rule uses coverage alone. No hold-out benchmark claim follows.

## P2 · different effects by architecture

On A, BHE attenuated the surplus gap for GLM by {g.pp:.2f} points (Holm {g.holm:.4f}) and the omission gap for UI-TARS by {u.pp:.2f} points (Holm {u.holm:.4f}). GLM's omission gap was already small. Gemma did not clear either corrected threshold. UI-TARS shares Qwen ancestry. The evidence supports the placement effect on one independent architecture, without a general two-effect replication. GLM and Gemma failed the earlier agreement gate.

For GLM A, Sham produced 503 surplus replies in 2,400 IN trials and six in 2,400 OUT trials. BHE produced 11 and zero. Agreement rose from 1,165 to 1,469 on IN, while OUT moved from 1,464 to 1,462. On IN, Sham's filtered score was 1,485. Moving the metadata outside or filtering can recover much of the strict gap. This is no evidence of a universal advantage over a grammar. See [the earlier grammar study](../bhe_grammar_q400/results/20261230T100742Z-a21e/REPORT.md) for the distinct decoder intervention.

|Panel|Model|Arm|Parents|TJ M %|TP M %|IN E %|OUT E %|L pp|K pp|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
"""+''.join('|'+'|'.join(map(str,r))+'|\n' for r in p2)
    prose+="""
The B comparison retains 57 episodes of 4,102 after exposure and image exclusion. All contain taps. The Qwen external family is incomplete. Other B models show heterogeneous sensitivity, including a much larger Sham omission gap for Gemma than GLM. The external result remains exploratory. Synthetic status is a serialization probe. No observed feedback or online outcome was tested.

## P3 · history argument names first

|Panel|Model|Arm|Parents|OO %|NO %|ON %|NN %|d O|d N|C|Empty penalty|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
"""+''.join('|'+'|'.join(map(str,r))+'|\n' for r in schema)
    prose+=f"""
For Qwen Sham, the two simple effects were {qq('A','d_O_S')} and {qq('A','d_N_S')} points on A, and {qq('B','d_O_S')} and {qq('B','d_N_S')} on B. The moderation C(S) minus C(Z) was {qq('A','B')} and {qq('B','B')} points respectively. These are incomplete comparisons. For each of the other models moderation was negative on both panels. In particular, GLM A moved from C={num(val('A','g','C_S'))} to {num(val('A','g','C_Z'))}. BHE can increase sensitivity to a spelling mismatch. Both naming directions should be reported. One alternative vocabulary cannot establish a general mechanism.

Under mismatch, Qwen Sham A had {mismatch('A','q','S','Y'):.2f}% strict agreement and {mismatch('A','q','S','alias'):.2f}% with unambiguous aliases allowed. Operation agreement was {mismatch('A','q','S','A'):.2f}%. The alias score is diagnostic. The model can emit the right operation and use an illegal field. An interface that insists on exact spelling would still reject it.

## Prespecified families and uncertainty

Effects are in percentage points. Seed intervals use paired parents. Crossed intervals independently resample parents and whole episodes, retaining tap strata. The unadjusted p-values of incomplete comparisons are descriptive only. Their family slots remain one. Constant tests have undefined t statistics. Absence of significance is inconclusive.

|Panel|Model|Test|Pairs|Cases|Estimate|Seed 95%|Crossed 95%|Holm p|
|---|---|---|---:|---:|---:|---|---|---:|
"""+''.join('|'+'|'.join(map(str,r)).replace('\\_','_')+'|\n' for r in rows)
    prose+="""
## Reviewer-facing limits

An action record can omit information that the next executable command requires. Reordering log syntax or attaching metadata differently changes both the representation and token count. On Qwen A, mean lengths were 637.31 and 632.66 tokens for TJ and TP, and 664.48 and 668.55 for IN and OUT. The comparisons do not measure real interface frequencies. The zero-invalidity result for prior reconstructed named taps used 41 selected cases and a different schedule. It does not guarantee legality under new key vocabularies. Eligibility and overlapping apps restrict generalization. No result establishes planning improvement, causal imitation, online task success or a cost advantage.
"""
    tex1=r"""\subsection{Do format effects transfer across backbones?}
\label{sec:p23-transfer}
We held the operation key fixed and compared omission after JSON versus plain tap histories and surplus fields after inline versus separate synthetic status.
On 400 AndroidControl screens (303 with taps), the reduction in the surplus gap for GLM was """+num(g.pp)+r""" points (Holm $p="""+f'{g.holm:.4f}'+r"""$).
UI-TARS showed a """+num(u.pp)+r""" point reduction in the omission gap ($p="""+f'{u.holm:.4f}'+r"""$), but shares Qwen ancestry.
Neither Gemma comparison cleared correction. GLM and Gemma had failed an earlier action agreement gate.
Only 57 eligible GUIOdyssey episodes remained. We treat those comparisons as exploratory.
Table~\ref{tab:p23-focal} reports the full test families, including unavailable slots.

\paragraph{Do matching argument names help?}
With the operation key fixed to \texttt{event}, we crossed two history and two output vocabularies.
The Qwen Sham contrasts for original and renamed output were """+qq('A','d_O_S')+' and '+qq('A','d_N_S')+r""" points on AndroidControl.
Only """+str(a)+r""" of eight parent pairs were complete.
For all three other backbones the average alignment contrast increased under BHE on both panels.
Improved resilience to surplus fields therefore need not extend to argument spelling.
"""
    tex2=r"""\subsection{Format and argument-name controls}
\label{app:p23}
The first letter denotes the history. O is original and N renamed. Renaming changes only the five argument keys, leaving values and units unchanged.
Define $d_O=Y_{OO}-Y_{NO}$ and $d_N=Y_{NN}-Y_{ON}$.
Then $C=(d_O+d_N)/2$ and moderation is $C_S-C_Z$.
Empty-log controls remain separate.
For each paired parent we averaged screens equally. Paired intervals use the parent as the unit. We separately resampled parents and screens 10,000 times.
Three Holm families covered external transfer, architectural replication and Qwen alignment.
Missing slots entered correction at one. Tables~\ref{tab:p23-format} and~\ref{tab:p23-schema} report both arms.

The partial snapshot includes """+f'{snap:,}'+r""" new responses and 35,296 archived observations. We retained all invalid replies.
Only """+str(b)+r""" Qwen pairs contributed to external format estimates and """+str(b3)+r""" to external naming estimates. The sample is too small for a transfer claim.
The 57 external histories all included taps and overlapped earlier source task templates. Status was synthetic and no online rollout passed the isolation gate.
"""
    zh=f"""# 阶段性结论

已封存并评分 {snap:,} 条新预测，尚缺 {missing:,} 条，另有 35,296 条 P1 历史对照。外部样本 57 例，统计功效不足。Qwen 的 P3 A、P2 B、P3 B 分别仅有 {a}、{b}、{b3} 对完整父种子，相关检验按缺失保留校正位置。

AndroidControl 上，GLM 的多余字段差距缩小 {g.pp:.2f} 个百分点，UI-TARS 的遗漏差距缩小 {u.pp:.2f} 个百分点，均通过 Holm 校正。Gemma 两项均未通过。GLM 和 Gemma 未通过早期动作一致性门槛，UI-TARS 与 Qwen 同源。

字段名一致时的严格匹配率通常更高。三个完整模型的命名一致性效应在 BHE 下反而增大。Qwen 的效应调节尚无完整证据。合成状态不代表真实执行反馈，在线任务未启动。
"""
    return {ROOT/'paper_summary.json':summary,ROOT/'PAPER_RESULTS.md':prose,ROOT/'SUMMARY_ZH.md':zh,
            O/'subsection.tex':tex1,O/'appendix.tex':tex2,O/'tables.tex':tab}
def audit():
    for file,body in render().items():assert file.read_text()==body,file.name
    for name in ['forest','schema']:
        z=figure_data(load('contrasts'),name)
        pd.testing.assert_frame_equal(z,pd.read_csv(O/'figures'/(name+'.csv')),check_exact=False,atol=1e-9,rtol=1e-9)
        for ext in ['pdf','png']:assert (O/'figures'/(name+'.'+ext)).stat().st_size>5000
    g=load('summary')
    q=g[(g.panel=='A')&(g.model=='g')&g.cell.isin(['IN','OUT'])].set_index(['arm','cell'])
    assert q.loc[[('S','IN'),('S','OUT'),('Z','IN'),('Z','OUT')],['E','Y']].values.tolist()==[[503,1165],[6,1464],[11,1469],[0,1462]]
    assert q.loc[('S','IN'),'filtered']==1485
    print('Paper tables, text, summary and both figure datasets verified')
if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--write']:
        for file,body in render().items():file.write_text(body)
    audit()
