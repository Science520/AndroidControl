"""Render only fully scored, audited phases. Run from the registered client after analysis."""
from pathlib import Path
import csv,json,subprocess,collections,sys
import fitz
W=Path(__file__).resolve().parent
A=W.parent/'history_acl_v5_closedloop/private'
P=W/'paper'
def read(p):return json.loads(p.read_bytes())
def table(p):return list(csv.DictReader((W/p).open()))
def online():
    first,second=[read(A/f'live-{seed}/summary.json') for seed in [5101,5102]]
    assert first['successes']==1 and first['scored']==16 and second['planned']==16
    g=read(A/'live-5102/episodes.json')
    assert len(g)==16 and sum(v['reward']==1 for v in g)==second['successes']
    byform=[]
    for f in 'TH':
        a=[r for r in g if r['cell'][0]==f and r['reward'] is not None]
        byform.append(str(sum(r['reason']=='invalid_missing' for r in a))+'/'+str(len(a)))
    return (r'On two AndroidWorld templates \citep{aw}, the first seed achieved one success in 16 development episodes. Six of eight T episodes ended on missing arguments, compared with zero of eight H episodes. '
        +f'The second seed scored {second["scored"]} of 16 episodes with {second["successes"]} successes and {second["infra_failed"]} infrastructure failures. Missing arguments ended {byform[0]} scored T and {byform[1]} scored H episodes. Hardware, precision and emulator instance changed. We keep the seeds separate and draw no conclusion about task success.\n')
def label(t):
    if t['suite']=='event':return 'Event field'
    if t['suite']=='replica':return 'Panel R'
    z,fmt,arm,ref=t['contrast'].split('_')
    return fmt.title()+' '+('aligned' if arm=='match' else 'opposite')
def results(tests,d):
    yes=[k for k,v in d['beneficial'].items() if v]
    gates=d['event_gate']
    text=[r'\paragraph{Follow-up outcomes.}']
    for k,s in [('event','original adapters'),('transfer','training forks')]:
        if gates[k]:text.append('All '+s+' passed the event capability checks.')
        else:text.append('Some '+s+' failed the event capability check. We treat event results for this set as descriptive.')
    text.append('Of four training contrasts, '+str(len(yes))+' met the joint transfer criteria in Appendix~'+r'\ref{app:rules}.')
    for k in yes:
        text.append(label(dict(suite='transfer',contrast=k))+' met all criteria.')
    text.extend([r'\begin{table}[t]\centering\fontsize{10}{12}\selectfont',
        r'\setlength{\tabcolsep}{3pt}\resizebox{\linewidth}{!}{\begin{tabular}{@{}llrr@{}}\toprule',
        r'Comparison & Error & Change (95\% CI) & $p_H$\\\midrule'])
    for t in tests:
        v={k:float(t[k]) for k in ('pp','lo','hi','holm')}
        p='<.001' if v['holm']<.001 else '%.3f'%v['holm']
        key='M' if t['outcome']=='M' else 'Field'
        text.append(label(t)+' & '+key+' & $%.2f [%.2f,%.2f]$ & $%s$'%(v['pp'],v['lo'],v['hi'],p)+r'\\')
    text.extend([r'\bottomrule\end{tabular}}',r'\caption{Prespecified follow-up contrasts in pp with paired seed intervals and Holm-adjusted probabilities. The first two diagnostic targets are the T field contrast and the panel interaction. Aligned and opposite compare the respective T training arms with full records.}\end{table}'])
    return '\n'.join(text)+'\n'
def render():
    a=read(W/'restoration.json');b=read(W/'private/status.json')
    assert a['verified']==55 and b['state']=='DONE' and b['cleanup_verified'] and b['charged_sequences']==329300 and b['training_exposures']==90000 and b['holders_ok']
    assert sum(int(t['n']) for t in table('rates.csv'))==329300
    tests=table('primary.csv'); d=read(W/'decision.json')
    assert len(tests)==12 and len(table('gates.csv'))==70 and len(d['beneficial'])==4
    (P/'results.tex').write_text(results(tests,d))
    lines=['# 三组实验完成记录','',f'55 个任务通过恢复检查，累计新增 90,000 次训练曝光、329,300 次生成、{a["gpu_hours"]:.2f} GPU 小时。','',
        '差异按百分点计。新字段为同名减异名，新面板为 T 减 H 的匹配差异，训练为对应类型日志臂减完整日志臂。区间为配对种子 t 区间。','',
        '|比较|指标|差值|95% 区间|Holm p|符号检验 p|','|---|---|---:|---:|---:|---:|']
    for t in tests:
        lines.append('|%s|%s|%.2f|[%.2f, %.2f]|%.4f|%.4f|'%(label(t),t['outcome'],*(float(t[k]) for k in ('pp','lo','hi','holm','sign'))))
    lines+=['','## 解释边界','']
    for k,v in d['event_gate'].items():lines.append('- '+k+(' 的 event 能力检查全数通过。' if v else ' 有 event 能力检查未通过，该组 event 结果仅供描述。'))
    for k,v in d['beneficial'].items():lines.append('- '+k+(' 达到预设的迁移改善标准。' if v else ' 未达到预设的迁移改善标准。'))
    lines+=['','完整结果见 [contrasts.csv](contrasts.csv)，错误率与分母见 [rates.csv](rates.csv)，逐卡检查见 [restoration.json](restoration.json)。']
    (W/'FINAL.md').write_text('\n'.join(lines)+'\n')
def build():
    subprocess.run(['bash',P/'build.sh'],check=True)
    doc=fitz.open(P/'main.pdf')
    assert len(doc)>5 and not doc.metadata.get('author')
    assert all('??' not in p.get_text() for p in doc)
    assert 'Overfull' not in (P/'main.log').read_text()
    print('rendered',len(doc),'pages')
if __name__=='__main__':
    if sys.argv[1:]!=['online']:render()
    (P/'online.tex').write_text(online());build()
