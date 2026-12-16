"""Aggregate only the completed witness, current registration and signed-off phases. No GPU operations."""
import csv, json, hashlib
from pathlib import Path
from datetime import datetime, timezone
from health import read, records, n, j, longest
def utc(t):
    return datetime.fromtimestamp(t,timezone.utc).isoformat(timespec='milliseconds')
def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def make():
    root=n.parents[3]
    assert (j/'witness.stop').exists()
    obs=list(records(j/'witness.jsonl'))
    transitions=list(records(j/'transition.jsonl'))
    assert all(x['supervisor'] and x['original'] and len(x['cards'])==4 for x in obs)
    summary=dict(begin=utc(obs[0]['at']),end=utc(obs[-1]['at']),count=len(obs),
                 max_sample_gap_s=round(max(y['at']-x['at'] for x,y in zip(obs,obs[1:])),3),
                 max_heartbeat_age_s=max(x['age'] for x in obs),transition_count=len(transitions),
                 gate=utc(read(j/'confirm.gate.json')['at']),cards=[],phases={})
    series={}
    for i in range(4):
        allc=[dict(r['cards'][i],t=r['at']) for r in obs]
        series[i]=allc
        assert all(z['i']==i and z['ctx'] and z['sup'] for z in allc)
        free=[z for z in allc if not z['job']]
        assert all(z['st'] not in ('T','t','Z',None) and z['contexts']==1 for z in free)
        summary['cards'].append(dict(index=i,free=len(free),free_min=min(z['u'] for z in free),
            transition_zero=sum(t['gpus'][i]['utilization']==0 for t in transitions),
            zero_free=sum(z['u']==0 for z in free),zero_total=sum(z['u']==0 for z in allc),
            longest_zero_samples=longest(z['u']==0 for z in allc)))
    out=[]
    for phase in ('pilot','full','confirm'):
        a=j/phase
        checks=read(a/'checksums.json')
        valid=read(j/(phase+'.valid'))
        assert valid['receipt']==digest(a/'checksums.json')
        assert valid['scored']==digest(n/(phase+'_scores.json'))
        assert all(digest(root/x)==d for x,d in checks.items())
        for name in ('fresh.json','end-verify.json'):
            v=read(a/name)
            assert v['verified'] and not v['outstanding_suspensions'] and not v['anomalies']
        jobs=read(root/(a/'lease').read_text().strip()/'result.json')['jobs']
        assert len(jobs)==3
        summary['phases'][phase]=dict(checks_passed=len(checks),validated=utc(valid['utc']),jobs=len(jobs))
        for job in sorted(jobs,key=lambda x:x['gpu_index']):
            i=job['gpu_index']
            sample=[z for z in series[i] if z['job']==job['name']]
            assert sample and all(x['contexts'] in (1,2) for x in sample)
            last=max(z['t'] for z in sample if z['contexts']==2)
            after=[z for z in sample if z['t']>last]
            gone=after[0]['t']
            active=next(z['t'] for z in after if z['st'] not in ('T','t',None,'Z') and z['u']>0)
            out.append(dict(phase=phase,gpu=i,job=job['name'],begin=utc(job['started']),
                last_two_contexts=utc(last),first_holder_only=utc(gone),owner_observed_exit=utc(job['ended']),
                running_nonzero=utc(active),from_single_context_s=round(active-gone,3),
                from_owner_exit_s=round(active-job['ended'],3),zeros_after_context=sum(z['u']==0 and z['t']<active for z in after),
                longest_zero_samples=longest(z['u']==0 for z in sample)))
    with (n/'handoff.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(out[0]))
        wr.writeheader()
        wr.writerows(out)
    (n/'witness_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
if __name__=='__main__':make()
