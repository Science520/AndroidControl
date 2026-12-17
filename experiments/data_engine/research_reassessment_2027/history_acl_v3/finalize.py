"""Called by the owner only after rereading all six lease receipts and fresh end preflight."""
from costs import *
import csv
from ledger import ledger
def main():
    sig=read(P/'writing.json')
    assert all(digest(F/f)==h for f,h in sig.items())
    h=read(P/'final.json')
    assert h['no_remaining_leases'] and h['all_workers_supervised'] and h['watch_uuid_match'] and h['supervisor_unchanged']
    assert not read(MAN.parent/'private/allocations.json') and len(h['samples'])==3
    assert not read(V2/'gate_dev_v2.json')['pass'] and all(not (J/k).exists() for k in ['B3','B9'])
    assert not (P/'STOP_AFTER_PHASE').exists()
    for m in ('confirmation','pilot'):
        f=F/(m+'_freeze.json')
        assert all(digest(ROOT/k)==v for k,v in read(f)['files'].items())
    for f in sorted(P.glob('*-*/end.json')):
        a=read(f);assert a['verified'] and not a['anomalies'] and not a['outstanding_suspensions']
    assert len(list(P.glob('*-*/end.json')))==6
    check_old()
    for cmd,cwd in [(['sha256sum','--quiet','-c','FINAL.sha256'],V2),(['sha256sum','--quiet','-c',str(V2/'private/archive.sha256')],ROOT),(['sha256sum','--quiet','-c','SHA256SUMS'],ARCH)]:
        subprocess.run(cmd,cwd=cwd,check=True)
    subprocess.run([sys.executable,'-B',F/'verify_aggregates.py'],check=True)
    c,v=audit(True)
    u=[[g['util_pct'] for g in s['cards']] for s in h['samples']]
    assert all(min(z)>0 and len(z)==4 for z in u)
    ver=read(F/'paper_check.json')
    assert ver['anonymous'] and not ver['overfull_or_missing'] and ver['content_pages']<=4 and not ver['unresolved']
    latency=max(r['exit_to_active'] for r in v['jobs'])
    span=max(r['holder_only_to_active'] for r in v['jobs'])
    rec=max(r['exit_to_receipt'] for r in v['jobs'])
    assert time.time()<read(P/'control/start.json')['deadline_unix']
    r=dict(complete=True,final_review_utc=now(),charges=c,receipts=c['receipts'],leases=6,pending=0,
        independent_samples=len(u),final_utilization=u,max_witness_gap=v['max_gap'],gaps_over_5s=v['over5'],
        witness_per_card=v['cards'][0]['samples'],max_exit_to_in_use=latency,max_to_receipt=rec,max_holder_only_to_in_use=span,
        study_wall_seconds_to_audit=round(time.time()-read(P/'control/start.json')['start_unix'],2),supervisors_unchanged=True,watch_preserved=True,
        uncovered_zero=sum(x['unassigned_zero'] for x in v['cards']),assigned_zero=sum(x['assigned_zero'] for x in v['cards']),
        confirmation=digest(F/'confirmation_freeze.json'),pdf=digest(F/'paper/main.pdf'))
    put(F/'final.json',r)
    msg=f"""# A100 逐卡恢复与成本

{r['final_review_utc']}。所有 6 个登记的 v5 租约均经两次核验，中间重新现场预检并连续采样三次。结尾另一次核验已全部通过。17 份暂停意图与 17 份恢复回执匹配，账本为空，原 holder 进程、监督进程和每六小时监控保持运行。每个任务限额 40 GiB，最多并发三张卡。管理器、配置及登记未修改。

|卡|独立样本|无租约样本|无租约 0%|最低未租用利用率|租约内 0% 样本|回执|末次三次利用率 %|
|---|---:|---:|---:|---:|---:|---:|---|
"""
    for a in v['cards']:
        i=a['gpu']
        msg+=f"|{i}|{a['samples']}|{a['unassigned']}|{a['unassigned_zero']}|{a['idle_min']}%|{a['assigned_zero']}|{a['receipts']}|{' / '.join(str(x[i]) for x in u)}|\\n"
    msg+=f"""
只在登记的实验租约内发生短时 0% 采样，涉及模型载入、推理间隔和交还。未租用时共 {r['uncovered_zero']} 次。独立采样最大间隔 {v['max_gap']} 秒。离散观测无法保证任意瞬时都大于零。E 并发结束时，心跳曾短时报告 holders_ok 为假。逐秒记录和 v5 回执均已核实，下一次预检无残留。控制器逐卡串行恢复，未人为延迟。v5 记录任务结束到首次观测到原 holder 运行且利用率非零最长 {latency} 秒，到完成回执最长 {rec} 秒。独立观察中，从最后一个计算任务的上下文消失、只剩 holder 到首次非零最长 {span} 秒。三个起算点和终点不同。

新实验共预扣与保存 {c['charged']} 条，包含 {c['generations']} 次生成和 {c['prefix_total']} 条条件路径，后者含 {c['fixtures']} 条单条检查。0 次重试。按 v5 任务运行时间逐卡相加为 {c['gpu_seconds']} GPU 秒，约 {c['gpu_hours']} GPU 小时，峰值 {c['peak_MiB']} MiB。该值包含加载，不含历史实验、CPU 分析和 holder 占用。详见 [任务](costs.csv)、[逐次交还](handoffs.csv)、[覆盖](coverage.csv) 和 [最终快照摘要](final.json)。原始 UUID 及进程身份仅存受限目录。
"""
    put(F/'GPU_AUDIT.md',msg);ledger();print(r)
if __name__=='__main__':main()
