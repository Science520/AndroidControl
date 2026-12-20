"""Refresh the manuscript from checked aggregates. Keep the original Holm table."""
from pathlib import Path
import csv,subprocess
W=Path(__file__).resolve().parent
p=W/'paper/results.tex'
rows=list(csv.DictReader((W/'exploratory_counts.csv').open()))
assert [int(r['missing']) for r in rows if r['arm']=='complete' and r['form']=='T']==[2171,1075,858]
for a in ('match','mismatch'):
    v=[r for r in rows if r['arm']==a and r['form']=='T']
    assert sum(int(r['n']) for r in v)==30910 and all(int(r['missing'])==0 for r in v)
table=p.read_text().split(r'\begin{table}',1)[1]
p.write_text(r'''\paragraph{Complete arguments in both training arms.}
Each T-trained arm omitted arguments in 0/30,910 T replies. The continued H control omitted them in 2,171/11,240 JSON, 858/11,240 prose and 1,075/8,430 unseen-field replies. The last two conditions were tested separately. The decrease holds in all five seeds. With both arms at zero we cannot rank them. Variation in each paired difference comes entirely from the five unequal control rates. Holm-adjusted probabilities are .135 for prose and .196 for the unseen field. Of four training contrasts, 0 met the joint criteria in Appendix~\ref{app:rules}. All original adapters passed the event checks. At seed 5102 all three continuations failed the complete-log event check, including the control (218 agreements against a minimum of 219). We treat these event transfer estimates as descriptive.

\paragraph{Exploratory cost on complete records.}
The protocol lacked a check on this cost. Across eleven cells per form, H agreement was 38.31\% in the control and 35.62\% and 35.76\% after aligned and opposite T training. Averaging those arms within seed, agreement changed by $-2.63$ pp $[-4.17,-1.09]$. Type agreement changed by $-3.39$ pp $[-5.26,-1.53]$. The share of \texttt{wait} rose from 6.7\% to 11.0\%, with no such reference in N. On C the H agreement change was $-2.52$ pp $[-4.34,-0.71]$.

Under T the three rates were 32.92\%, 36.29\% and 36.08\%. Write $Y(u,v)$ for agreement after training on $u$ and testing on $v$, pooling the two T arms equally. The estimated gain under T was $3.26$ pp $[-0.07,6.59]$. The difference of gains
\[
\Gamma=[Y(T,T)-Y(H,T)]-[Y(T,H)-Y(H,H)]
\]
was $5.89$ pp $[1.42,10.36]$. For the aligned arm, write $\Delta Y=ma+c$, with $m$ the control omission rate, $a$ agreement on those items after training and $c$ the change elsewhere divided by all items. Thus $13.28\%\times0.268-0.19$ pp gives $3.37$ pp. Some 85\% of these repairs preserve the declared type, yet only 27\% agree with the demonstration.

\paragraph{Exploratory reversal in prose.}
For the five H continuations, the matched-minus-mismatched omission differences in type-only JSON were $7.40$ pp $[2.21,12.60]$ for an \act{} request and $17.54$ $[7.75,27.33]$ for \kin{}. In prose the corresponding differences were $11.49$ $[1.22,21.77]$ and $-4.31$ $[-9.31,0.70]$. Averaging requests, prose logs using \act{} instead of \kin{} raised omissions by $7.90$ pp $[0.54,15.26]$. The estimates track the log word in prose. The original \evt{} comparison alone also confounds the word and the match.

\begin{table}'''+table)
subprocess.run(['bash',W/'paper/build.sh'],check=True)
