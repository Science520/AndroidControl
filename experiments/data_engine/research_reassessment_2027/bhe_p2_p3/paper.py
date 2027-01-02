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
    assert snap==239784 and missing==0 and pair.unpaired.sum()==0 and f.complete.all()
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
        rows.append([r.panel,NAMES[r.model],r.contrast.replace('_',r'\_'),r.df+1,r.episodes,num(r.pp),ci(r.lo,r.hi),ci(r.cross_lo,r.cross_hi),(f'{r.holm:.3g}' if r.holm<.0001 else f'{r.holm:.4f}') if r.complete else 'n/a'])
    tab=tex(rows,'Planned tests in percentage points. Intervals condition on parents or resample parents and episodes. Holm corrections apply within the three families. Panel A is AndroidControl and B is GUIOdyssey.','Panel & Model & Effect & Pairs & Cases & Est. & Seed 95\\% & Crossed 95\\% & Holm $p$','lllrrrrrr','focal')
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
        online=jsonfile('online/feasibility'),runtime=jsonfile('elapsed'),continuation=jsonfile('continuation'),reconciliation=load('reconciliation').to_dict('records'),limitations=['B underpowered','No observed feedback','GLM and Gemma agreement gate failed','UI-TARS shares Qwen ancestry','Shared-device resumption for interrupted Qwen blocks'])
    summary=json.dumps(obj,allow_nan=False,separators=(',',':'),sort_keys=True)+'\n'
    g=f[(f.model=='g')&(f.contrast=='K_gap')].iloc[0]
    u=f[(f.model=='t')&(f.contrast=='L_gap')].iloc[0]
    def qq(p,k):return num(val(p,'q',k))
    def hp(panel,e):
        r=f[(f.model=='q')&(f.panel==panel)&(f.contrast==e)].iloc[0]
        return f'{r.holm:.4g}' if r.holm<.0001 else f'{r.holm:.4f}'
    def sign(panel,e):
        r=f[(f.model=='q')&(f.panel==panel)&(f.contrast==e)].iloc[0]
        return int(r.positive)
    sha_b=cell('B','q','S','IN')
    assert [sha_b.n,sha_b.E,sha_b.status,sha_b.A,sha_b.Y,sha_b.filtered]==[456,53,33,335,160,170]
    assert [cell('B','q',a,h).E for a,h in [('S','OUT'),('Z','IN'),('Z','OUT')]]==[1,0,0]
    assert [cell('B','q',a,h).M for a,h in [('S','TJ'),('S','TP'),('Z','TJ'),('Z','TP')]]==[5,0,0,0]
    assert [cell('B','q',a,h).Y for a,h in [('S','OUT'),('Z','IN'),('Z','OUT')]]==[170,162,167]
    assert cell('B','q','Z','IN').A==333
    prose=f"""# P2 and P3 offline results

All {snap:,} planned new replies were sealed and scored, including the 23,428 generated after switching to shared GPU scheduling. Each non-Qwen backbone contributed 63,480 replies. Qwen contributed 49,344. All 26 pairs are complete on each panel. P2 on A reuses 35,296 P1 responses from eight Qwen pairs. The 656 P1 naming observations were checked and excluded. P3 uses new anchors throughout. A is previously studied and B is a small transfer panel. The archived comparisons contribute no fresh replications.

## P2 · different effects by architecture

On A, BHE attenuated the surplus gap for GLM by {g.pp:.2f} points (Holm {g.holm:.4f}) and the omission gap for UI-TARS by {u.pp:.2f} points (Holm {u.holm:.4f}). GLM's omission gap was already small. Gemma did not clear either corrected threshold. UI-TARS shares Qwen ancestry. The evidence supports the placement effect on one independent architecture, without a general two-effect replication. GLM and Gemma failed the earlier agreement gate.

For GLM A, Sham produced 503 surplus replies in 2,400 IN trials and six in 2,400 OUT trials. BHE produced 11 and zero. Agreement rose from 1,165 to 1,469 on IN, while OUT moved from 1,464 to 1,462. On IN, Sham's filtered score was 1,485. Moving the metadata outside or filtering can recover much of the strict gap. This is no evidence of a universal advantage over a grammar. See [the earlier grammar study](../bhe_grammar_q400/results/20261230T100742Z-a21e/REPORT.md) for the distinct decoder intervention.

|Panel|Model|Arm|Parents|TJ M %|TP M %|IN E %|OUT E %|L pp|K pp|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
"""+''.join('|'+'|'.join(map(str,r))+'|\n' for r in p2)
    prose+=f"""
The B comparison retains 57 episodes of 4,102 after exposure and image exclusion. All contain taps. The Qwen external family has all eight paired parents. Other B models show heterogeneous sensitivity, including a much larger Sham omission gap for Gemma than GLM. The external result remains exploratory. Synthetic status is a serialization probe. No observed feedback or online outcome was tested.

### What transfers on Qwen?

Over 456 B trials per cell, Sham emitted 53 surplus replies on IN and one on OUT. Only 33 of the 53 contained the literal status key. BHE had zero surplus replies on either template. The surplus gap fell by {num(val('B','q','K_gap','E'))} points with all eight parents positive (Holm {hp('B','K_gap')}). In contrast, the omission totals were five versus zero for Sham and zero versus zero for BHE. Only {sign('B','L_gap')} parents showed a positive omission change (Holm {hp('B','L_gap')}). P1 on A had a larger Sham omission gap. Panel separation, source overlap and the small denominator limit generalization.

The reduction in syntax errors did not imply an equal gain in action agreement. On B IN the strict match count moved from 160 to 162 and operation agreement from 335 to 333. Filtering Sham IN yielded 170 filtered matches. Moving status outside yielded 170 strict matches with Sham. BHE OUT gave 167. BHE IN minus Sham OUT was {qq('B','ZIN-SOUT')} points in strict agreement. This comparison changes both training and formatting. The two representations differ in token length as well as structural attachment.

## P3 · history argument names first

|Panel|Model|Arm|Parents|OO %|NO %|ON %|NN %|d O|d N|C|Empty penalty|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
"""+''.join('|'+'|'.join(map(str,r))+'|\n' for r in schema)
    prose+=f"""
For Qwen Sham, the two simple effects were {qq('A','d_O_S')} and {qq('A','d_N_S')} points on A, and {qq('B','d_O_S')} and {qq('B','d_N_S')} on B. The moderation C(S) minus C(Z) was {qq('A','B')} and {qq('B','B')} points respectively. Both panels use all eight Qwen pairs. For each of the other models moderation was negative on both panels. In particular, GLM A moved from C={num(val('A','g','C_S'))} to {num(val('A','g','C_Z'))}. BHE can increase sensitivity to a spelling mismatch. Both naming directions should be reported. One alternative vocabulary cannot establish a general mechanism.

Under mismatch, Qwen Sham A had {mismatch('A','q','S','Y'):.2f}% strict agreement and {mismatch('A','q','S','alias'):.2f}% with unambiguous aliases allowed. Operation agreement was {mismatch('A','q','S','A'):.2f}%. The alias score is diagnostic. The model can emit the right operation and use an illegal field. An interface that insists on exact spelling would still reject it.

On B the corresponding strict and alias-normalized rates were {mismatch('B','q','S','Y'):.2f}% and {mismatch('B','q','S','alias'):.2f}%. The original-output direction was much smaller than the renamed-output direction, especially on B. The no-log Sham penalties were {qq('A','no_log_penalty_S')} and {qq('B','no_log_penalty_S')} points on A and B. For Qwen the alignment contrast passed correction on A and B (Holm {hp('A','C_S')} and {hp('B','C_S')}). Moderation did not pass on either (Holm {hp('A','B')} and {hp('B','B')}). Both crossed moderation intervals span zero. This supports a vocabulary-specific alignment effect, with limited evidence for a benefit from BHE against spelling mismatch.

### Where the mismatch appears

For the original-history, renamed-output cell on B, Sham produced {cell('B','q','S','ON').I} invalid replies among 456. The requested operation was still correct in {cell('B','q','S','ON').A} of 456 replies overall. All {cell('B','q','S','ON').history_key} history-only spelling errors in this cell counted as strict failures. With the opposite mismatch there were {cell('B','q','S','NO').I} invalid replies. The BHE interaction was small, and the BHE matched-cell means also fell slightly on B. This prevents a straightforward robustness interpretation.

## Prespecified families and uncertainty

Effects are in percentage points. Seed intervals use paired parents. Crossed intervals independently resample parents and whole episodes, retaining tap strata. All 14 slots are represented. Descriptive comparisons outside these families do not support additional significance claims. Constant tests have undefined t statistics. Absence of significance is inconclusive.

|Panel|Model|Test|Pairs|Cases|Estimate|Seed 95%|Crossed 95%|Holm p|
|---|---|---|---:|---:|---:|---|---|---:|
"""+''.join('|'+'|'.join(map(str,r)).replace('\\_','_')+'|\n' for r in rows)
    prose+="""
## Runtime and provenance

The first inspection covered 216,356 replies. The continuation kept the original inputs, parameters, training parents and physical device pairing. It completed the fixed grid with shared devices. All original scores were preserved. An interrupted worker resumed after its holder check, with 190 missing replies and no repeated completed trials. The offline total was 50.98 device-hours, including shared time and technical checks. See [runtime evidence](AUDIT.md) for timing boundaries.

## Reviewer-facing limits

An action record can omit information that the next executable command requires. Reordering log syntax or attaching metadata differently changes both the representation and token count. On Qwen A, mean lengths were 637.31 and 632.66 tokens for TJ and TP, and 664.48 and 668.55 for IN and OUT. The comparisons do not measure real interface frequencies. The zero-invalidity result for prior reconstructed named taps used 41 selected cases and a different schedule. It does not guarantee legality under new key vocabularies. Eligibility and overlapping apps restrict generalization. No result establishes planning improvement, causal imitation, online task success or a cost advantage.
"""
    tex1=r"""\subsection{Do format effects transfer across backbones?}
\label{sec:p23-transfer}
We held the operation key fixed and compared omission after JSON versus plain tap histories and surplus fields after inline versus separate synthetic status.
On 400 AndroidControl screens (303 with taps), the reduction in the surplus gap for GLM was """+num(g.pp)+r""" points (Holm $p="""+f'{g.holm:.4f}'+r"""$).
UI-TARS showed a """+num(u.pp)+r""" point reduction in the omission gap ($p="""+f'{u.holm:.4f}'+r"""$), but shares Qwen ancestry.
Neither Gemma comparison cleared correction. GLM and Gemma had failed an earlier action agreement gate.
Only 57 eligible GUIOdyssey episodes remained. The exploratory Qwen surplus gap fell by 11.40 points (Holm $p=0.0115$). Its omission gap fell by 1.10 points ($p=0.4991$). Sham and BHE agreed with the demonstration on 160 and 162 of 456 inline trials, respectively.
Table~\ref{tab:p23-focal} reports the full test families, including null and negative findings.

\paragraph{Do matching argument names help?}
With the operation key fixed to \texttt{event}, we crossed two history and two output vocabularies.
On AndroidControl, Qwen Sham gained """+qq('A','d_O_S')+' and '+qq('A','d_N_S')+r""" points with aligned names for original and renamed output, respectively.
Across eight Qwen pairs, the Sham alignment contrast was 25.66 points on AndroidControl and 16.12 points on GUIOdyssey (both Holm $p<0.001$). The corresponding reductions under BHE were 0.94 and 1.10 points (both Holm $p=0.0983$). These results concern the five tested keys.
On both panels the alignment contrast grew under BHE for each of the other three backbones.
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
Constant contrasts entered correction at one. Tables~\ref{tab:p23-format} and~\ref{tab:p23-schema} report both arms.

The completed offline grid includes """+f'{snap:,}'+r""" new responses and 35,296 archived observations. We retained all invalid replies.
All eight Qwen pairs contributed to both external analyses. The sample is too small for a transfer claim.
For GUIOdyssey, Sham's simple effects were 2.85 and 29.39 points. Allowing unambiguous aliases diagnostically raised agreement in the two mismatch cells from 21.38\% to 37.39\%. Aliases remain illegal in the primary measure. The continuation added 23,428 responses under shared GPU scheduling after inspection of an interim snapshot. We preserved all earlier scores and the frozen test families.

The 57 external histories all included taps and overlapped earlier source task templates. Status was synthetic and no online rollout passed the isolation gate.
"""
    zh=f"""# 离线实验结论

已封存并评分 {snap:,} 条新预测，无缺失，另有 35,296 条 P1 历史对照。外部样本 57 例，统计功效不足。Qwen 的 P3 A、P2 B、P3 B 分别有 {a}、{b}、{b3} 对完整父种子。

AndroidControl 上，GLM 的多余字段差距缩小 {g.pp:.2f} 个百分点，UI-TARS 的遗漏差距缩小 {u.pp:.2f} 个百分点，均通过 Holm 校正。Gemma 两项均未通过。GLM 和 Gemma 未通过早期动作一致性门槛，UI-TARS 与 Qwen 同源。

在 GUIOdyssey 上，Qwen 的多余字段差距缩小 11.40 个百分点（Holm p=0.0115），遗漏差距缩小 1.10 个百分点（p=0.4991）。合成状态写在命令内时，严格动作匹配仅从 160/456 变为 162/456。

Qwen 的 Sham 分支在 AndroidControl 和 GUIOdyssey 上的命名一致性效应分别为 25.66 和 16.12 个百分点，两个方向大小不对称。三个非 Qwen 模型的命名一致性效应在 BHE 下反而增大。Qwen 的调节量为 +0.94 和 +1.10 个百分点，两项 Holm p 均为 0.0983，不能认定 BHE 能减轻命名不匹配的影响。合成状态不代表真实执行反馈，在线任务未启动。
"""
    return {ROOT/'paper_summary.json':summary,ROOT/'PAPER_RESULTS.md':prose,ROOT/'SUMMARY_ZH.md':zh,
            O/'subsection.tex':tex1,O/'appendix.tex':tex2,O/'tables.tex':tab}
def audit():
    import re
    for file,body in render().items():
        assert file.read_text()==body,file.name
        if file.suffix in {'.md', '.tex'}:
            assert not re.search(r'\{[a-zA-Z_]+\(',body),file.name
        if file.name=='PAPER_RESULTS.md':
            assert 'fell by 11.40 points' in body and 'Only 2 parents' in body
            assert 'BHE IN minus Sham OUT was -1.75 points' in body
    for name in ['forest','schema']:
        z=figure_data(load('contrasts'),name)
        pd.testing.assert_frame_equal(z,pd.read_csv(O/'figures'/(name+'.csv')),check_exact=False,atol=1e-9,rtol=1e-9)
        for ext in ['pdf','png']:assert (O/'figures'/(name+'.'+ext)).stat().st_size>5000
    g=load('summary')
    q=g[(g.panel=='A')&(g.model=='g')&g.cell.isin(['IN','OUT'])].set_index(['arm','cell'])
    assert q.loc[[('S','IN'),('S','OUT'),('Z','IN'),('Z','OUT')],['E','Y']].values.tolist()==[[503,1165],[6,1464],[11,1469],[0,1462]]
    assert q.loc[('S','IN'),'filtered']==1485
    focal=load('focal')
    def q(p,e):
        return focal[(focal.model=='q')&(focal.panel==p)&(focal.contrast==e)].iloc[0]
    for p,e,x,y in [('A','C_S',25.66,0.0),('B','C_S',16.12,0.0),('A','B',.94,.0983),('B','B',1.10,.0983),('B','L_gap',1.10,.4991),('B','K_gap',11.40,.0115)]:
        assert round(q(p,e).pp,2)==x and round(q(p,e).holm,4)==y
    assert abs(jsonfile('elapsed')['disjoint_device_seconds']/3600-50.98)<.005
    print('Paper tables, text, summary and both figure datasets verified')
if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--write']:
        for file,body in render().items():file.write_text(body)
    audit()
