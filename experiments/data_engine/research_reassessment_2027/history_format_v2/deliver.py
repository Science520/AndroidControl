"""Only public aggregates are rendered. Each section is conditional on verified artifacts."""
from v2 import *
from lease_review import coverage
import csv,io
def table(name,data):
    if not data:return
    buf=io.StringIO()
    writer=csv.DictWriter(buf,fieldnames=list(dict.fromkeys(k for v in data for k in v)),lineterminator='\n')
    writer.writeheader();writer.writerows(data);put(F/name,buf.getvalue())
def pp(v):return f"{v['pp']:+.2f} [{v['lo']:.2f}, {v['hi']:.2f}]"
def plot(data):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator
    labels=[('I_event','Invalidity interaction, event'),('I_kind','Invalidity interaction, kind'),('Y_T_event-T','Type only, event − action'),('Y_H_event-H','Full, event − action'),('Y_T_event-D','Type only, event − omission'),('Y_H-D','Full, action − omission')]
    fig,ax=plt.subplots(figsize=(10.8,5.1))
    navy='#182f49';teal='#007668';blue='#315ca4'
    fig.subplots_adjust(left=.322,right=.74,top=.78,bottom=.24)
    fig.text(.04,.91,'Does the history key affect the next action?',fontsize=17,color=navy,weight='bold')
    fig.text(.04,.837,'AndroidControl   /   Cohort C   /   Three fixed 3B adapters   /   1,000 paired episodes',color=navy,fontsize=10.5)
    for j,(key,label) in enumerate(labels):
        v=data[key];y=len(labels)-1-j
        col=teal if j<2 else blue
        ax.plot([v['lo'],v['hi']],[y,y],lw=1.7,marker='|',ms=7,c=col)
        ax.scatter(v['pp'],y,s=35,color=col,zorder=3)
        ax.text(1.05,y,pp(v),va='center',transform=ax.get_yaxis_transform(),color=col,fontsize=10)
    ax.set_yticks(list(range(6))[::-1],[z[1] for z in labels],color=navy)
    ax.set_ylim(-.55,5.55);ax.axvline(0,color=navy,lw=.9)
    ax.axhline(3.5,color='#e0e7ef');ax.grid(axis='x',color='#e0e7ef');ax.set_axisbelow(True)
    ax.tick_params(length=0,pad=7);ax.xaxis.set_major_locator(MaxNLocator(6));ax.spines[:].set_visible(False)
    ax.set_xlabel('Difference in percentage points',labelpad=7)
    fig.text(.04,.092,'Top two rows show the reduction in invalidity for type-only histories minus the reduction for full histories.',fontsize=9,color=navy)
    fig.text(.04,.049,'Other rows show offline agreement differences. Bars are 95% percentile intervals from 10,000 paired episode draws.',fontsize=9,color=navy)
    for ext in ['pdf','png']:fig.savefig(F/f'paired.{ext}',dpi=185,metadata={'CreationDate':None} if ext=='pdf' else {})
    plt.close(fig)
def gpu():
    z=coverage();snap=read(P/'final.json')
    put(F/'final.json',snap);put(F/'coverage.json',z)
    table('coverage.csv',z['cards']);table('handoffs.csv',z['jobs'])
    lines=['# GPU 逐卡审计','',f"每卡采样 {z['cards'][0]['samples']} 次。独立观察最大间隔 {z['max_gap']} 秒，超过 5 秒共 {z['over5']} 次。按 UUID 和进程启动身份核验。未分配按共享账本定义。已租用时包含加载、推理与交接，零利用率采样次数不等于精确秒数。",'',
        '|GPU|掩码|未分配健康 / 总数|未分配零值|租约内零值|v5 通过 / 未保留|回执|末三次 %|','|---|---|---:|---:|---:|---:|---:|---|']
    for c in z['cards']:
        i=c['gpu'];u=' / '.join(str(s['cards'][i]['util_pct']) for s in snap['samples'])
        lines.append(f"|{i}|{c['uuid']}|{c['unassigned']-c['unassigned_zero']} / {c['unassigned']}|{c['unassigned_zero']}|{c['assigned_zero']}|{c['monitor_ok']} / {c['monitor_total']}|{c['receipts']}|{u}|")
    lines+=['','|阶段|GPU|首次单上下文到活跃 s|管理器退出到活跃 s|退出到回执 s|v5 最大间隔 s|峰值 MiB|','|---|---:|---:|---:|---:|---:|---:|']
    for j in z['jobs']:lines.append('|'+ '|'.join(str(j[k]) for k in ('phase','gpu','holder_only_to_active','exit_to_active','exit_to_receipt','max_management_gap','peak'))+'|')
    lines+=['','v5 在逐卡检测到退出后恢复原 worker。首个单上下文采样近似 CUDA 释放，控制器串行核验会产生等待。每次租约均复查意图与回执、verify、preflight、再次 verify 和连续三次四卡健康观测。末次检查原监督进程和 worker 在位，每卡单一上下文，共享账本为空，独立告警会话正常。采样不能排除短于间隔的波动。','']
    put(F/'GPU_AUDIT.md','\n'.join(lines))
def finish(state,reason):
    gpu()
    ag=[];eff=[];trans=[];dev=[];ledger=[];token=[]
    lines=['# 历史记录的字段名和下一步输出','',f'**{state}**　{reason}','','[冻结方案](PLAN.md) · [相关工作](RELATED.md) · [执行命令](COMMANDS.md) · [逐卡审计](GPU_AUDIT.md)','']
    for ph in PHASES:
        for k in [1,2]:
            d=attempt_dir(ph,k)
            if (d/'launch.json').exists():
                from cycle import finished
                ledger.append(dict(phase=ph,attempt=k,requested=count(ph),stored=finished(d),v5=read(d/'v5.exit'),receipts=read(d/'audit.json')['receipts'],launch=digest(d/'launch.json'),audit=digest(d/'audit.json')))
        f=F/f'{ph}_tokens.json'
        if f.exists():
            t=read(f)
            for j,label in enumerate(t['order']):token.append(dict(phase=ph,arm=label,mean=t['mean'][j],minimum=t['min'][j],maximum=t['max'][j],n=t['n']))
    lines+= [f"共请求 {sum(v['requested'] for v in ledger)} 次，存储 {sum(v['stored'] for v in ledger)} 次生成，含开发集批量核对。未启动阶段为 "+(', '.join(p for p in PHASES if all(z['phase']!=p for z in ledger)) or '无')+'。','']
    for tag in ['C3','B','C9']:
        f=F/f'{tag}_results.json'
        if not f.exists():continue
        outputs=read(f)
        for ph,r in outputs.items():
            if ph=='between':
                lines+=['B 上 9B 相对 3B 的 H−D 增益差为 '+pp(r)+' 个百分点。模型族、训练、分词和图像处理不同。','']
                eff.append(dict(phase='B',group='all',contrast='9B minus 3B H-D',**r));continue
            lines+=['## '+ph,'',f"等长敏感性分析含 {r['matched_n']} 条。完整结果见 [配对表](effects.csv) 与 [动作诊断](arms.csv)。",'','|比较|百分点和 95% 区间|正 / 负配对|','|---|---:|---:|']
            for group in ('all','matched'):
                for k,v in r[group].items():
                    eff.append(dict(phase=ph,group=group,contrast=k,**v))
                    if group=='all':lines.append(f"|{k}|{pp(v)}|{v['wins']} / {v['losses']}|")
            lines+=['','|历史|正确 / 总数|无效|缺参数|输出别名|合法同类型|指针错误|','|---|---:|---:|---:|---:|---:|---:|']
            for arm,v in r['arms'].items():
                row={k:t for k,t in v.items() if not k.endswith('_ci')}
                for field in ('Y','I'):
                    for metric in ('pp','lo','hi'):row[field+'_'+metric]=v[field+'_ci'][metric]
                ag.append(dict(phase=ph,arm=arm,**row))
                lines.append(f"|{arm}|{v['Y']} / {v['n']}|{v['I']}|{v['omission']}|{v['alias']}|{v['type_match']}|{v['wrong_pointer']}|")
            trans.extend(dict(phase=ph,**t) for t in r['transitions'])
            lines+=['','通过条件 '+str(r['checks']),'']
            if ph.startswith('C'):
                lines+=['按预设标准'+('推荐' if r['passed'] else '不推荐')+' event。交互项正值表示仅类型历史的无效率下降更多。只有错误变为严格正确才计入胜。','']
            if ph=='C3':
                x=r['all']
                plot(x)
                lines+=['[论文图](paired.pdf) · [配对错误流向](transitions.csv)','',
                    '## ACL paragraph','',
                    f"On 1,000 held-out AndroidControl interruptions, we varied the key in past action records while fixing the next-action schema. Across three fixed 3B adapters, replacing action with event reduced invalidity by {x['I_event']['pp']:.2f} percentage points more for type-only than for full histories (95% paired episode bootstrap CI {x['I_event']['lo']:.2f} to {x['I_event']['hi']:.2f}). Offline agreement changed by {x['Y_T_event-T']['pp']:+.2f} and {x['Y_H_event-H']['pp']:+.2f} points, respectively. Lexical sensitivity remains an alternative explanation.",'']
    lines+=['## 9B 共同接口','', '|阶段|U2 合法|flag 合法|U2 点击|S2 启动|批量一致|峰值 MiB|通过|','|---|---:|---:|---:|---:|---:|---:|---|']
    for p in (*DEV,'V'):
        if not (F/f'{p}_result.json').exists():continue
        v=decision(p)
        lines.append(f"|{p}|{v['U2']}/{v['states']}|{v['flag']}/{v['states']}|{v['click']}/{v['ref']}|{v['named']}/{v['launch']}|{v['fixture'].get('exact','—')}|{v['peak_mib']:.1f}|{v['pass']}|")
        dev.append({k:z for k,z in v.items() if k not in ('outputs',)})
    if not (F/'B_results.json').exists():lines+=['','没有解封 B 的比较，跨模型迁移仍待验证。']
    lines+=['','无效始终计错。所有对比在轨迹内先平均固定适配器，再用同一队列的 10,000 次配对重抽样给出双侧百分位区间。原始记录有两次先前点击横坐标略大于 1，保留原值。按字段名干预仍改变词汇和熟悉度，无法直接识别内部复制过程。离线示范一致性不能推断真实任务成功。','','下一步可在训练中平衡字段使用频率，并独立交叉更改历史键和目标键。若同名关系起作用，切换输出规范时，漏参差异应随同名关系转移。','']
    for f,items in [('arms',ag),('effects',eff),('transitions',trans),('development',dev),('generations',ledger),('tokens',token)]:table(f+'.csv',items)
    put(F/'REPORT.md','\n'.join(lines))
    put(P/'archive.sha256',''.join(f'{digest(f)}  {f.relative_to(ROOT)}\n' for f in sorted(P.glob('*-*/*')) if f.is_file() and f.parent.name.split('-')[0] in PHASES))
    put(F/'SHA256SUMS',''.join(f'{digest(f)}  {f.name}\n' for f in sorted(F.iterdir()) if f.is_file() and f.name!='SHA256SUMS'))
