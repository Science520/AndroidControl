"""Watch lease telemetry, never read generations. Return early on a change or a gap."""
import json,sys,time,re,datetime
from pathlib import Path
from health import j,n,sec,read,records
def tailrow(file):
    with file.open('rb') as f:
        f.seek(max(0,file.stat().st_size-16384))
        lines=f.read().splitlines()
    for x in lines[::-1]:
        if x.endswith(b'}'): return json.loads(x)
    raise ValueError('no complete log entry')
def check(phase):
    a=j/phase
    w=tailrow(j/'witness.jsonl')
    assert time.time()-w['at']<8 and w['age']<=20 and w['supervisor'] and w['original'], 'heartbeat/telemetry problem'
    states=[]
    for c in w['cards']:
        assert c['ctx'] and c['sup'] and (c['job'] or c['st'] not in ('T','t',None,'Z')), 'unassigned holder missing'
        states.append((c['i'],c['st'],c['u'],c['contexts']))
    now=datetime.datetime.now(datetime.timezone.utc).strftime('%H:%M:%S')
    if (j/'follow.exit').exists():
        return 'end', [now, 'sequence exit',read(j/'follow.exit'),states]
    if (a/'driver.exit').exists():return 'end',[now,'driver exit',read(a/'driver.exit'),states]
    wrapper=a/'wrapper.log'
    leases=[line.split()[2] for line in wrapper.read_text().splitlines() if line.startswith('v5 lease ')] if wrapper.exists() else []
    if not leases:return 'startup',[now,'waiting for lease',states]
    l=Path(leases[0])
    if not (l/'monitor.jsonl').exists():return 'startup',[now,'waiting for monitor',states]
    mon=tailrow(l/'monitor.jsonl')
    if not (l/'restoration_report.json').exists():
        assert time.time()-sec(mon['at'])<17 and mon['holder_parent_alive'] and mon['heartbeat_age_seconds']<20
    for g in mon['gpus']:
        assert g['holder_worker']['alive']
        assert g['lease_state']=='reserved_for_research' or g['holder_worker']['proc_state'] not in ('T','t',None,'Z')
        assert not any(c['attributed_to']=='unattributed' for c in g['cuda_processes'])
    events=list(records(l/'events.jsonl'))
    steps=[]
    for log in sorted(l.glob('jobs/*.log')):
        s=log.read_text()
        if 'Traceback (most recent call last)' in s or 'OutOfMemoryError' in s:
            raise RuntimeError(log.name+' error')
        hits=re.findall('^[0-9]+$',s,re.M)
        steps.append(int(hits[-1]) if hits else -1)
    event=events[-1]['event'] if events else 'none'
    msg=[now,steps,states,'age',w['age'],'events',len(events),event]
    return 'released' if (l/'restoration_report.json').exists() else 'run',msg
def main(p,duration):
    t0=time.monotonic()
    last=None
    prev=0
    while True:
        try:kind,msg=check(p)
        except (json.JSONDecodeError,ValueError):
            time.sleep(1)
            kind,msg=check(p)
        t=time.monotonic()
        if kind=='end' or (last and last!=kind) or t-t0>=duration or t-prev>240 or not last:
            print(p,kind,*msg,flush=True);prev=t
        if kind=='end' or (last and last!=kind) or t-t0>=duration:break
        last=kind
        time.sleep(min(10,max(.1,duration-(t-t0))))
if __name__=='__main__':main(sys.argv[1],float(sys.argv[2]))
