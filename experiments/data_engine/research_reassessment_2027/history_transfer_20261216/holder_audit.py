"""Independent task handoff and continuous health reconstruction from witness + v5 evidence."""
from design import *
from monitor import records,longest
from report import table
from datetime import datetime,timezone
def utc(t):return datetime.fromtimestamp(t,timezone.utc).isoformat(timespec='milliseconds')
def run():
    stream=list(records(J/'witness.jsonl'))
    assert all(v.get('supervisor') and v['original'] and v['age']<20 and len(v['cards'])==4 for v in stream)
    gap=max(b['at']-a['at'] for a,b in zip(stream,stream[1:]))
    assert gap<=5
    per=[];events=[];mgr=[];phasechecks=[]
    for i in range(4):
        c=[dict(x['cards'][i],at=x['at']) for x in stream]
        idle=[g for g in c if not g['job']]
        assert all(g['sup'] and g['ctx'] and g['i']==i for g in c)
        assert all(z['st'] not in (None,'T','t','Z') and z['contexts']==1 for z in idle)
        a=dict(gpu=i,uuid=get(D0/'private/current.json')['gpus'][i]['uuid'][:12]+'…',
               samples=len(c),unassigned=len(idle),unassigned_zeros=sum(z['u']==0 for z in idle),
               min_unassigned=min(z['u'] for z in idle),v5_unreserved=0,v5_ok=0,receipts=0,jobs=[],
               assigned_zero_samples=sum(z['u']==0 and bool(z['job']) for z in c),
               longest_zero_samples=longest(z['u']==0 for z in c),max_gap_s=round(gap,3))
        for phase in ['A','dev','B3','B9']:
            path=N/f'{phase}_gpu.json'
            if not path.exists():continue
            result=get(path)
            g=result['gpus'][i]
            assert result['verified'] and g['uuid']==a['uuid']
            a['v5_unreserved']+=g['unreserved']
            a['v5_ok']+=g['verified_running']
            mgr.append(dict(phase=phase,gpu=i,uuid=g['uuid'],unreserved=g['unreserved'],verified=g['verified_running'],
                holder_faults=g['v5_identity_context_faults'],unassigned_stops=g['unreserved_stopped'],loading_zeros=g['loading_zero'],
                during_zeros=g['inference_zero'],release_zeros=g['release_zero'],last_state=g['last_state'],last_util=g['last_util']))
            if i==0:
                phasechecks.append(dict(phase=phase,begin=result['start'],last=result['last'],monitor=result['monitor_samples'],
                    witness=result['witness_samples'],max_v5_gap=result['max_v5_gap'],max_witness_gap=result['max_witness_gap'],
                    max_heartbeat_age=result['heartbeat_max_s'],intents=result['receipts'],verified=result['receipts'],outstanding=result['remaining'],
                    final_samples=result['post_checks'],supervisor_unchanged=result['supervisor_unchanged'],strict=result['strict_v3']))
                assert digest(J/phase/'evidence.json')==result['evidence']
                assert all(digest(ROOT/k)==d for k,d in get(J/phase/'evidence.json').items())
            for job in result['jobs']:
                if job['gpu_index']!=i:continue
                aa=[z for z in c if z['job']==job['name']]
                assert aa and g['jobs']==[job['name']]
                last=max(x['at'] for x in aa if x['contexts']==2)
                since=[z for z in c if z['at']>last]
                single=since[0]
                assert single['contexts']==1
                active=next(z for z in since if z['contexts']==1 and z['u']>0 and z['st'] not in ('T','t'))
                a['jobs'].append(job['name']);a['receipts']+=1
                events.append(dict(phase=phase,gpu=i,job=job['name'],start=utc(job['started']),manager_exit=utc(job['ended']),
                    first_holder_only=utc(single['at']),active=utc(active['at']),after_single_s=round(active['at']-single['at'],3),
                    after_manager_s=g['first_active_after_exit_s'],receipt_s=g['verified_after_exit_s'],
                    seconds=job['runtime_seconds'],device_peak_MiB=job['peak_gpu_memory_mib'],mean_util=job['mean_gpu_utilization'],
                    longest_zero_samples=longest(z['u']==0 for z in aa)))
        a['jobs']=' | '.join(a['jobs']) or 'holder'
        per.append(a)
    assert sum(x['verified'] for x in phasechecks)==len(events)
    table('coverage.csv',per);table('handoff.csv',events);table('phases.csv',phasechecks);table('monitor.csv',mgr)
    log(utc(stream[0]['at']),utc(stream[-1]['at']),len(stream),'observations per card')
if __name__=='__main__':run()
