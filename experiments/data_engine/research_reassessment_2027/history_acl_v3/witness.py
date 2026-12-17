"""Read-only independent one-second witness, using device UUID and live kernel state."""
import os,time,sys,json
from pathlib import Path
import pynvml as nv
n=Path(__file__).resolve().parent
j=n.parent/'history_dsw34193_20261215/private'
v=j/'site/experiments/gui_factory/resource_manager/v5_selective'
sys.path.insert(0,str(v))
import selective as m
read=lambda p:json.loads(p.read_text())
def run():
    nv.nvmlInit()
    b=m.Live()
    cfg=b.profile()
    parent,=m.h3.matching(cfg)
    first=m.inspect(b,cfg,parent)
    assert first["ok"] and not read(b.registry) and parent==read(j/"supervisor.json")
    hw=[(item,nv.nvmlDeviceGetHandleByUUID(item['gpu_uuid'])) for item in first['workers']]
    old=read(j/'current.json')['supervisor']
    t=0
    with (n/'private/witness.jsonl').open('x') as log:
        while not (n/'private/witness.stop').exists():
            now=time.monotonic()
            try:
                ledger=read(b.registry)
                heart=m.heartbeat(cfg)
                row=dict(at=time.time(),supervisor=m.v3.alive(parent),original=m.v3.alive(old),age=round(time.time()-heart['at'],2),cards=[])
                for item,h in hw:
                    w=item['identity']
                    f=m.proc_fields(w['pid'])
                    i=item['gpu']
                    procs=nv.nvmlDeviceGetComputeRunningProcesses(h)
                    pid=heart['gpus'][i]['worker_pid']
                    supervised=bool(f and int(f[1])==parent['pid'] and m.v3.alive(w) and w['pid']==pid and heart['pid']==parent['pid'])
                    entry=ledger.get(item['gpu_uuid'],{})
                    r=dict(i=i,u=nv.nvmlDeviceGetUtilizationRates(h).gpu,st=f[0] if f else None,
                           sup=supervised,ctx=item['cuda_pids'][0] in [z.pid for z in procs],
                           contexts=len(procs),mib=sum(z.usedGpuMemory for z in procs)//1048576,job=entry.get('job'))
                    row['cards'].append(r)
                    if not (supervised and r['ctx']) or (not r['job'] and r['st'] in ('T','t')):
                        print(m.v3.now(),'attention',r,flush=True)
                if t%60==0: print(m.v3.now(),t,[(z['i'],z['st'],z['u'],z['job']) for z in row['cards']],flush=True)
            except Exception as exc:
                row=dict(at=time.time(),error=repr(exc))
                print('telemetry exception',row,flush=True)
            print(json.dumps(row,separators=(',',':')),file=log,flush=True)
            t+=1
            time.sleep(max(0,now+1-time.monotonic()))
if __name__=='__main__':run()
