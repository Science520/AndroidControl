"""Independent post-release checks. Invoke only after a complete scored phase."""
import hashlib,json,time,sys,statistics,math
from pathlib import Path
from health import inspect,records,sec,read,n,j
h=n.parent/'history_resume_20261215'
sys.path.insert(0,str(h))
from experiment import SEEDS,cases,arms,payload,jobs,PRIVATE,OUT,sha,digest,save,ROOT
from score import align,obtain,archived_later,compare
import numpy as np
def verify(phase):
    a=j/phase
    assert phase in ['pilot','full','confirm']
    if phase!='pilot':assert (j/'pilot.valid').exists()
    if phase=='confirm':
        assert (j/'confirm.decision').read_text().strip()=='GO' and (j/'full.valid').is_file()
    assert read(a/'wrapper.exit')==read(a/'driver.exit')==0
    l=ROOT/(a/'lease').read_text().strip()
    assert l.parent==ROOT/'experiments/gui_factory/leases' and l.name.startswith('history-'+phase+'-')
    assert digest(l/'lease.json')==(l/'lease.sha256').read_text().strip()
    v=ROOT/'experiments/gui_factory/resource_manager/v5_selective'
    m=read(l/'lease.json')
    assert m['version']==5 and m['backend']=='live' and m['controller_sha256']==digest(v/'selective.py')
    assert read(l/'spec.json')==jobs(phase)==read(PRIVATE/f'{phase}_jobs.json')
    assert m['spec_sha256']==sha(json.dumps(jobs(phase),sort_keys=True))
    assert m['holder_parent']==read(j/'supervisor.json')
    assert read(v/'private/allocations.json')=={}
    for f in [a/'fresh.json',l/'history-verification.json',l/'restoration_report.json']:
        r=read(f)
        assert r['verified'] and not r['anomalies'] and r['outstanding_suspensions']==0
    assert r['lease_id']==m['lease_id'] and r['v3_inspect_passed'] is True
    assert r['holder_parent_unchanged'] and not r['holder_relaunched'] and not r['duplicate_holder_parents']
    assert r['holder_parent']==read(j/'supervisor.json') and r['suspension_intents']==r['verified_resume_receipts']==3
    receipts=list(l.glob('gpu-*-resumed-*.json'))
    intents=list(l.glob('gpu-*-intent-*.json'))
    assert len(receipts)==len(intents)==3
    for it in intents:
        rec,=[read(p) for p in receipts if read(p)['intent']==it.name]
        assert rec['verified'] and not rec['notes'] and rec['worker']==read(it)['worker']
        assert min(rec['utilization_samples'][-2:])>=50 and rec['proc_state'] not in ('T','t',None)
    assert len(r['gpus_never_reserved'])==1 and len(r['gpus_ever_reserved'])==3
    assert all(x['ok'] and len(x['workers'])==4 and not x['foreign'] for x in r['final_checks'])
    verifies=[read(p) for p in l.glob('verification-*.json')]
    assert len(verifies)>=2 and all(z['verified'] and z['strict_v3_check'] and z['check']['ok'] for z in verifies)
    rel=read(l/'released.json')
    assert rel['original_holder_workers_restored'] and rel['holder_parent_unchanged']
    res=read(l/'result.json')
    assert res['all_jobs_succeeded'] and res['restoration_verified'] and not res['anomalies']
    assert len(res['jobs'])==3 and len({x['gpu_index'] for x in res['jobs']})==3
    assert not list(l.glob('recovery-failure*'))
    mon=inspect(phase,True)
    assert mon['errors']==mon['supervisor_faults']==0 and mon['heartbeat_max_s']<=20
    assert mon['max_v5_gap']<11 and mon['max_witness_gap']<3
    for g in mon['gpus']:
        assert g['unreserved']==g['verified_running']
        assert g['witness_faults']==g['unreserved_stopped']==g['v5_identity_context_faults']==g['foreign']==0
        assert g['last_state'] in ('restored','holder_running') and g['last_util']>0
    mon.update(verified_receipts=3,unchanged_parent=True,strict_v3=True,ledger_entries=0,remaining_suspensions=0)
    save(n/(phase+'_gpu.json'),mon)
    print(phase,'verified supervisor, receipts, final worker states, monitoring and unallocated workers',flush=True)
    req=read(PRIVATE/f'{phase}.json')
    val=cases(phase)
    assert req==payload(phase,val)
    assert len(req)=={'pilot':1106,'full':553,'confirm':10000}[phase]
    assert len(val)==(2000 if phase=='confirm' else 553)
    assert len(set(x['episode_id'] for x in val))==(1000 if phase=='confirm' else 130)
    files=[f for f in (OUT/phase).glob('*.jsonl')]
    assert {f.name for f in files}=={str(s)+'.jsonl' for s in SEEDS}
    perf=[]
    for s in SEEDS:
        name=f'{phase}_{s}'
        job,=[x for x in res['jobs'] if x['name']==name]
        assert job['state']=='exited' and job['exit_code']==0 and not job['violation'] and not job['timed_out']
        assert job['gpu_uuid']==m['gpus'][job['gpu_index']]['uuid']
        assert job['peak_gpu_memory_mib']<=40960+545
        if phase=='confirm':assert (j/'confirm.decision').stat().st_mtime<job['started']
        f=OUT/phase/f'{s}.jsonl'
        assert f.read_bytes().endswith(b'\n')
        data=list(records(f))
        assert len(data)==len(req) and len(align(data,req,s))==len(data)
        assert [x['id'] for x in data]==[x['id'] for x in req]
        assert all(x['seconds']>0 and math.isfinite(x['seconds']) and 0<=x['tokens']<=96 and x['peak_bytes']>0 for x in data)
        secs=[z['seconds'] for z in data]
        perf.append(dict(seed=s,gpu=job['gpu_index'],predictions=len(data),runtime_s=job['runtime_seconds'],
            generation_s=round(sum(secs),2),p50_s=round(statistics.median(secs),4),p95_s=round(float(np.quantile(secs,.95)),4),
            allocated_peak_mib=round(max(x['peak_bytes'] for x in data)/1048576,2),device_peak_mib=job['peak_gpu_memory_mib'],
            mean_utilization=job['mean_gpu_utilization']))
    save(n/f'{phase}_timing.json',perf)
    print(phase,'verified every ID, seed, order, prompt and image hash',sum(x['predictions'] for x in perf),flush=True)
    raw=obtain(phase,val)
    if phase=='full':raw.update(obtain('pilot',val))
    if phase!='confirm':raw.update(archived_later(val))
    scores=read(OUT/phase/'scores.json')
    assert compare(val,raw,phase)==scores
    k=scores['primary']
    grp=scores['groups']['interrupted']
    primary=grp['contrasts'][k]['accuracy']
    assert primary['defined_draws']==10000 and len(primary['per_seed'])==3
    if phase=='pilot':
        assert (PRIVATE/'pilot_blind.json').is_file() and (PRIVATE/'pilot_mapping.json').is_file()
    if phase=='full':
        p=read(OUT/'pilot/scores.json')['groups']['interrupted']
        for k0 in ['R','U']:
            assert grp['cells'][k0]==p['cells'][k0]
        t=grp['cells']['Full']['accuracy']
        u=grp['cells']['U']['accuracy']
        gain=p['contrasts']['R-U']['accuracy']
        assert t['sum']-u['sum']==gain['sum']+primary['sum']
        assert abs(t['pp']-u['pp']-gain['pp']-primary['pp'])<.00003
        assert np.max(np.abs(np.array(t['per_seed'])-u['per_seed']-np.array(gain['per_seed'])-primary['per_seed']))<.00003
        from audit import Paired,outcomes
        pair=Paired([v['episode_id'] for v in val])
        total=pair.estimate(outcomes(val,raw['Full'])[0]-outcomes(val,raw['U'])[0],np.ones(len(val),bool))
        save(n/'additive.json',dict(full_minus_u=total,r_minus_u=gain,full_minus_r=primary))
    save(n/f'{phase}_scores.json',scores)
    sources=files+[OUT/phase/'scores.json',l/'lease.json',l/'monitor.jsonl',l/'result.json',l/'restoration_report.json',
            l/'history-verification.json',l/'events.jsonl',a/'fresh.json',a/'wrapper.log',a/'before.log',a/'after.log',
            PRIVATE/f'{phase}.json',PRIVATE/f'{phase}_jobs.json']+intents+receipts+list((l/'jobs').glob('*.log'))
    if phase=='pilot': sources.extend([PRIVATE/'pilot_blind.json',PRIVATE/'pilot_mapping.json'])
    save(a/'checksums.json',{str(f.relative_to(ROOT)):digest(f) for f in sources})
    save(j/f'{phase}.valid',dict(utc=time.time(),primary=k,estimate=primary,scored=digest(OUT/phase/'scores.json'),receipt=digest(a/'checksums.json')))
    print('PASSED',phase,k,primary,flush=True)
if __name__=='__main__':verify(sys.argv[1])
