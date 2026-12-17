"""Typeset appendix tables directly from complete sanitized paired statistics."""
from figures import readcsv,OUT
import json
def row(fields):
    return ' & '.join(str(x) for x in fields)+r' \\'+'\n'
def table(cols,h,body,caption):
    return (r'\begin{table*}[t]'+'\n'+r'\centering'+'\n'+r'\begin{tabular}{@{}'+cols+'@{}}\n'+r'\toprule'+'\n'+row(h)+r'\midrule'+'\n'+body+r'\bottomrule'+'\n'+r'\end{tabular}'+'\n'+r'\caption{'+caption+'}\n'+r'\end{table*}'+'\n')
def num(x):return f'{float(x):.2f}'
def pair(x):return f'{num(x["est"])} [{num(x["lo"])}, {num(x["hi"])}]'
def arm(a):return '$'+a.replace('_event','_{e}').replace('_kind','_{k}')+'$'
def run():
    text=r'\section{Policy and diagnostic breakdowns}'+'\n'
    text+=r'Tables below preserve the denominator even when a proposal is invalid. Counts use policy--episode pairs. Confidence intervals use the episode as the resampling unit. Each row of a policy comparison uses exactly the same episodes for both inputs.'+'\n'
    lines=[];seeds=[];ctrl=[];strata=[]
    for c in 'CEOG':
        met={(x['group'],x['metric']):x for x in readcsv(c,'effects')}
        block=[]
        for z in readcsv(c,'arms'):
            if z['policy']!='all':continue
            a=z['arm']
            block.append(row([c,arm(a),z['n'],z['A'],z['AV'],z['VY'],z['Y'],z['I'],z['W'],pair(met['all','Y_'+a])]))
        lines.append(''.join(block))
        block=[]
        for s in ['20261125','20261126','20261127']:
            if ('seed_'+s,'Y_T-D') not in met:continue
            block.append(row([c,s]+[pair(met['seed_'+s,k]) for k in ['Y_T-D','Y_T_kind-D','Y_T_kind-T']]))
        seeds.append(''.join(block))
        strata.append(''.join(row([c,t.replace('_',' '),met[t,'Y_T-D']['n']]+[pair(met[t,k]) for k in ['Y_T-D','Y_T_kind-T','I_T']]) for t in ['latest','earlier','absent']))
    for c in ['P1','P2','M']:
        met={(x['group'],x['metric']):x for x in readcsv(c,'probe')}
        ctrl.append(''.join(row([c,t,met[t,'TS']['n']]+[pair(met[t,k]) for k in ['TS','HS','deltaS','deltaNC']]) for t in ['all','unique','repeat']))
    join=lambda x:('\\midrule\n').join(x)
    text+=table('llrrrrrrrl',['Cohort','Input','$N$','$A$','$A-V$','$V-Y$','$Y$','Invalid','Valid err.',r'$Y$ (\%), 95\% CI'],join(lines),r'Unconditional accounting. In C and E, full records are $H$, abbreviated records are $T$, and $D$ omits the field. O transfers the interface to GUIOdyssey. G changes the fitted policies on E. The aliases e and k denote \evt{} and \kin{}. The valid error column includes type errors as well as wrong arguments.')
    text+=table('lrlll',['Cohort','Seed','$g(T)$',r'$g(\Tk)$',r'$g(\Tk)-g(T)$'],join(seeds),r'Per-policy paired changes in percentage points with ordinary 95\% intervals. Individual signs are descriptive. The joint decision uses the policy average on E and adjusted intervals.')
    text+=table('llrlll',['Cohort','Type','$n$','$g(T)$',r'$g(\Tk)-g(T)$','$I(T)$'],join(strata),r'Exploratory splits by the recorded next action type. Latest means the last type matches, earlier means a match further back only, and absent means no visible match. Effects are in pp and invalidity is in percent. Brackets are pointwise 95\% intervals.')
    text+=table('llrllll',['Run','Types','$n$','$S_T$','$S_H$','Difference','Absent'],join(ctrl),r'Prefix contrasts in nats with 95\% intervals. Repeat denotes an additional occurrence of either selected type. Absent shift is the X minus Z contrast for the absent type in T minus the same contrast in H. P1 and P2 use the same discovery sample, with and without an extra space respectively.'.replace('with and without','without and with'))
    (OUT/'tables.tex').write_text(text)
if __name__=='__main__':run()
