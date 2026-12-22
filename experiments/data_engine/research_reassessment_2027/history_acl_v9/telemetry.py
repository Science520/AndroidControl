"""Read-only telemetry inspection. Does not open generated responses."""
from pathlib import Path
from datetime import datetime
import json,sys,time,itertools
n=Path(__file__).resolve().parent
j=n/'private'
def read(f): return json.loads(f.read_text())
def records(f):
    with f.open() as stream:
        for line in stream:
            if line.endswith('\n'):yield json.loads(line)
def sec(t):return datetime.fromisoformat(t).timestamp()
def longest(seq):
    return max((sum(1 for _ in g) for k,g in itertools.groupby(seq) if k),default=0)
def inspect(phase,final=False):
    a=j/phase
    lease=next(line.split()[2] for line in (a/'wrapper.log').read_text().splitlines() if line.startswith('v5 lease '))
    l=Path(lease)
    m=read(l/'lease.json')
    rows=list(records(l/'monitor.jsonl'))
    events=list(records(l/'events.jsonl'))
    start=sec(m['at'])
    stop=sec(rows[-1]['at'])+0.01 if final else time.time()
    ww=[r for r in records(j/'witness.jsonl') if start<=r['at']<=stop]
    failures=sum('error' in x for x in rows+ww)
    ww=[r for r in ww if 'error' not in r]
    rows=[r for r in rows if 'error' not in r]
    def gap(ts):return round(max([b-a for a,b in zip(ts,ts[1:])]+[0]),3)
    stats=dict(start=m['at'],last=rows[-1]['at'],monitor_samples=len(rows),witness_samples=len(ww),errors=failures,
               max_v5_gap=gap([sec(x['at']) for x in rows]),max_witness_gap=gap([x['at'] for x in ww]),
               heartbeat_max_s=max([x['heartbeat_age_seconds'] for x in rows]+[x['age'] for x in ww]),
               supervisor_faults=sum(not z['holder_parent_alive'] for z in rows)+sum(not z['supervisor'] or not z['original'] for z in ww),gpus=[])
    for g in m['gpus']:
        i=g['index']
        assert g['uuid']==read(n.parent/'history_dsw34193_20261215/private/current.json')['gpus'][i]['uuid']
        y=[x['gpus'][i] for x in rows]
        assert all(c['uuid']==g['uuid'] and c['index']==i for c in y)
        def held(c):
            z=c['holder_worker']
            return z['alive'] and all(z[k]==v for k,v in g['worker'].items()) and any(p['pid']==g['holder_cuda_pid'] and p['attributed_to']=='echo_holder_worker' for p in c['cuda_processes'])
        free=[c for c in y if c['lease_state']!='reserved_for_research']
        w=[z['cards'][i] for z in ww]
        assert all(c['i']==i for c in w)
        outside=[c for c in w if c['job'] is None]
        assigned=[c for c in w if c['job']]
        active=[k for k,c in enumerate(assigned) if c['u']>0 and c['contexts']>=2]
        begin=min(active,default=len(assigned))
        end=max(active,default=-1)
        x=dict(index=i,uuid=g['uuid'][:12]+'…',jobs=sorted(set(c['job'] for c in assigned)),
               unreserved=len(free),verified_running=sum(held(c) and c['holder_worker']['proc_state'] not in ('T','t',None,'Z') for c in free),
               v5_identity_context_faults=sum(not held(c) for c in y),
               foreign=sum(p['attributed_to']=='unattributed' for c in y for p in c['cuda_processes']),
               witness_faults=sum(not (c['sup'] and c['ctx']) for c in w),unreserved_witness=len(outside),
               unreserved_stopped=sum(c['st'] in ('T','t',None,'Z') for c in outside),
               unreserved_zero=sum(c['u']==0 for c in outside),
               unreserved_min_pct=min((c['u'] for c in outside),default=None),
               loading_zero=sum(c['u']==0 for c in assigned[:begin]),
               inference_zero=sum(c['u']==0 for c in assigned[begin:end+1]),
               inference_zero_run=longest(c['u']==0 for c in assigned[begin:end+1]),
               release_zero=sum(c['u']==0 for c in assigned[end+1:]) if active else 0,
               last_state=y[-1]['lease_state'],last_util=y[-1]['utilization'])
        if final and assigned:
            job,=[b for b in read(l/'result.json')['jobs'] if b['gpu_index']==i]
            restore,=[z for z in events if z['event']=='worker_resumed' and z.get('gpu')==i]
            x['verified_after_exit_s']=round(sec(restore['at'])-job['ended'],3)
            x['first_active_after_exit_s']=round(min(z['at'] for z in ww if z['at']>=job['ended'] and z['cards'][i]['u']>0 and z['cards'][i]['st'] not in ('T','t'))-job['ended'],3)
        stats['gpus'].append(x)
    return stats
if __name__=='__main__':
    z=inspect(sys.argv[1])
    print({k:v for k,v in z.items() if k!='gpus'})
    for c in z['gpus']:
        print(c['index'],c['last_state'],c['last_util'],'free',c['verified_running'],c['unreserved'],'zero',c['unreserved_zero'],c['loading_zero'],c['inference_zero'],c['release_zero'],'faults',c['v5_identity_context_faults'],c['witness_faults'],c['unreserved_stopped'],c['foreign'])
