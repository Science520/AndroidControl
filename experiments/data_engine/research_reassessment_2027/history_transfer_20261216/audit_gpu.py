"""Release evidence independent from scoring."""
from design import *
from monitor import inspect,records
def check(ph,after):
    a=J/ph
    assert get(J/f'{ph}.spec')==spec(ph)
    if ph!='A':
        assert get(N/'gate_A.json')['pass'] and digest(N/'gate_A.json')==get(N/'gate_A_digest.json')['sha256']
    if ph.startswith('B'):
        assert get(N/'gate_dev.json')['pass'] and digest(N/'gate_dev.json')==get(N/'gate_dev_digest.json')['sha256']
    if ph=='B9':assert get(N/'B3_gpu.json')['verified']
    if not after:
        assert not any(a.glob('*.jsonl'))
        last=list(records(J/'witness.jsonl'))[-3:]
        assert len(last)==3 and time.time()-last[-1]['at']<5
        for w in last:
            assert w['supervisor'] and w['age']<15
            assert all(z['ctx'] and z['sup'] and z['st'] not in (None,'T','t','Z') and not z['job'] and z['u']>0 and z['contexts']==1 for z in w['cards'])
        return
    l=ROOT/(a/'lease').read_text().strip()
    assert l.parent==ROOT/'experiments/gui_factory/leases'
    v=D0/'private/site/experiments/gui_factory/resource_manager/v5_selective'
    snapshot=get(a/'after.json')
    assert len(snapshot['samples'])==3 and all(len(s['cards'])==4 and all(x['util_pct']>0 for x in s['cards']) for s in snapshot['samples'])
    m=get(l/'lease.json')
    assert digest(l/'lease.json')==(l/'lease.sha256').read_text().strip()
    assert m['backend']=='live' and m['version']==5 and m['controller_sha256']==digest(v/'selective.py')
    assert m['spec_sha256']==sha(json.dumps(spec(ph),sort_keys=True)) and get(l/'spec.json')==spec(ph)
    assert get(v/'private/allocations.json')=={} and m['holder_parent']==get(D0/'private/supervisor.json')
    r=get(l/'restoration_report.json')
    for z in [get(a/'fresh.json'),get(a/'verify.json'),r]:
        assert z['verified'] and not z['anomalies'] and z['outstanding_suspensions']==0
    assert r['holder_parent_unchanged'] and not r['holder_relaunched'] and not r['duplicate_holder_parents'] and r['v3_inspect_passed']
    assert r['lease_id']==m['lease_id'] and r['holder_parent']==m['holder_parent']
    assert all(z['ok'] and len(z['workers'])==4 and not z['foreign'] for z in r['final_checks'])
    assert get(l/'released.json')['original_holder_workers_restored']
    verifies=[get(p) for p in l.glob('verification-*.json')]
    assert len(verifies)>=2 and all(z['verified'] and z['strict_v3_check'] and z['check']['ok'] for z in verifies)
    recs=list(l.glob('gpu-*-resumed-*.json'))
    intents=list(l.glob('gpu-*-intent-*.json'))
    count=len(spec(ph)['jobs'])
    assert count==len(recs)==len(intents)==r['suspension_intents']==r['verified_resume_receipts']
    for it in intents:
        rec,=[get(p) for p in recs if get(p)['intent']==it.name]
        assert rec['verified'] and not rec['notes'] and rec['worker']==get(it)['worker']
        assert rec['proc_state'] not in ('T','t',None,'Z') and min(rec['utilization_samples'][-2:])>=50
    res=get(l/'result.json')
    mon=inspect(ph,True)
    assert mon['errors']==mon['supervisor_faults']==0 and mon['heartbeat_max_s']<=20 and mon['max_witness_gap']<=5
    for g in mon['gpus']:
        assert g['unreserved']==g['verified_running']
        assert g['witness_faults']==g['unreserved_stopped']==g['v5_identity_context_faults']==g['foreign']==0
        assert g['last_state'] in ('restored','holder_running')
    assert len(r['gpus_never_reserved'])>=1 and res['restoration_verified']
    files=[l/f for f in ['lease.json','spec.json','events.jsonl','monitor.jsonl','result.json','released.json','restoration_report.json']]+recs+intents+list((l/'jobs').glob('*.log'))+[a/f for f in ['before.log','after.log','after.json','verify.json','fresh.json']]
    save(a/'evidence.json',{str(f.relative_to(ROOT)):digest(f) for f in files})
    mon.update(verified=True,receipts=len(recs),post_checks=3,strict_v3=True,remaining=0,supervisor_unchanged=True,
        evidence=digest(a/'evidence.json'),success=res['all_jobs_succeeded'],jobs=[{k:t[k] for k in ['name','exit_code','gpu_index','runtime_seconds','peak_gpu_memory_mib','mean_gpu_utilization','started','ended']} for t in res['jobs']])
    save(N/f'{ph}_gpu.json',mon)
    log('restoration',ph,count,'receipts validated, all four healthy')
    assert len(res['jobs'])==count and res['all_jobs_succeeded'] and not res['anomalies']
    for t in res['jobs']:
        assert t['state']=='exited' and t['exit_code']==0 and not t['timed_out'] and not t['violation']
        assert t['gpu_uuid']==m['gpus'][t['gpu_index']]['uuid'] and t['peak_gpu_memory_mib']<=41505
if __name__=='__main__':check(sys.argv[1],sys.argv[2]=='post')
