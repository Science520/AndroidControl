"""Record read-only, same-host observations. Never lease, signal or restore."""
import datetime as dt
import json,sys,time,os
from pathlib import Path
d=Path(__file__).resolve().parent
factory=d.parents[2]/'gui_factory'
sys.path.insert(0,str(factory/'resource_manager/v5_selective'))
import selective as v
def iso(s):
    return dt.datetime.fromtimestamp(s,dt.timezone.utc).isoformat(timespec='seconds')
def capture():
    reg=json.loads(v.h3.REGISTRY.read_text())
    live=v.Live()
    path=d/'private'/'observations.jsonl'
    start=time.monotonic()
    with path.open('x') as f:
        for n in range(13):
            time.sleep(max(0,start+5*n-time.monotonic()))
            data=live.snapshot()
            hb=v.heartbeat(reg)
            data['registered']=[g['uuid'] for g in reg['gpus']]
            data['matching_parents']=len(v.h3.matching(reg))
            data['last_heartbeat']=iso(hb['at']) if hb else None
            data['workers_visible']=[bool(v.proc_state(z['worker_pid'])) for z in hb['gpus']] if hb else []
            data['ledger_entries']=len(json.loads(live.registry.read_text()))
            data['pid_namespace']=os.readlink('/proc/self/ns/pid')
            print(json.dumps(data),file=f,flush=True)
            print(data['at'],n+1,'of 13', [i['utilization'] for i in data['gpus']],flush=True)
if __name__=='__main__': capture()
