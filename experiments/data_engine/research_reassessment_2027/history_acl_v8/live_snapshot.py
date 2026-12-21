"""Read-only live check for the current node. Print only masked aggregate results."""
import os,sys,json,time,subprocess
from pathlib import Path
from datetime import datetime,timezone
n=Path(__file__).resolve().parent.parent/'history_dsw34193_20261215'
j=n/'private'
def read(p):return json.loads(p.read_bytes())
v=j/'site/experiments/gui_factory/resource_manager/v5_selective'
sys.path.insert(0,str(v))
import selective as m
import pynvml as nv
def main():
    assert __debug__ and not any(k in os.environ for k in ('SELECTIVE_FAKE_DIR','SELECTIVE_FAST','SELECTIVE_GRACE','GUI_GPU_LEASE'))
    nv.nvmlInit()
    b=m.Live()
    cfg=b.profile()
    superv,=m.h3.matching(cfg)
    assert read(j/'supervisor.json')==superv
    old=read(j/'current.json')
    assert superv!=old['supervisor'] and not m.v3.alive(old['supervisor']) and m.v3.alive(superv)
    assert read(b.registry)=={}
    p=n.parent/'history_execution_20261215/private'
    with (p/'observations.jsonl').open() as f:
        w=json.loads(next(f))['gpus']
    assert [(a['index'],a['uuid']) for a in w]==[(a['index'],a['uuid']) for a in old['gpus']]
    for sid in [(p/'watch.session').read_text().strip(),(j/'session').read_text().strip()+'-holder']:
        subprocess.run(['tmux','has-session','-t',sid],check=True)
    log=[json.loads(line) for line in (p/'watch.log').read_text().splitlines()]
    assert any(z['event']=='gmail_sender_ready' for z in log)
    due=[z['next_check'] for z in log if z['event']=='scheduled'][-1]
    assert datetime.fromisoformat(due).timestamp()>time.time()
    out=dict(displaced_standby_alive=False,watch_uuid_match=True,watch_next=due,sent=sum(r['event']=='alert_sent' for r in log),
             delivery_errors=sum(r['event']=='check_or_delivery_error' for r in log),samples=[])
    for rep in range(3):
        if rep: time.sleep(2)
        c=m.inspect(b,cfg,superv)
        assert c['ok'] and not c['foreign'] and len(c['workers'])==4
        assert read(b.registry)=={} and m.v3.alive(superv)
        heart=m.heartbeat(cfg)
        assert heart['pid']==superv['pid'] and time.time()-heart['at']<15
        cards=[]
        for worker in sorted(c['workers'],key=lambda g:g['gpu']):
            i=worker['gpu']
            assert old['gpus'][i]['uuid']==worker['gpu_uuid']==w[i]['uuid']
            h=nv.nvmlDeviceGetHandleByUUID(worker['gpu_uuid'])
            x,=nv.nvmlDeviceGetComputeRunningProcesses(h)
            assert x.pid==worker['cuda_pids'][0] and len(worker['cuda_pids'])==1
            state=m.proc_fields(worker['identity']['pid'])[0]
            assert state not in ('T','t','Z') and heart['gpus'][i]['worker_pid']==worker['identity']['pid']
            util=nv.nvmlDeviceGetUtilizationRates(h).gpu
            assert util>0
            cards.append(dict(gpu=i,uuid=worker['gpu_uuid'][:12]+'…',state=state,util_pct=util,context_mib=x.usedGpuMemory//1048576))
        out['samples'].append(dict(utc=datetime.now(timezone.utc).isoformat(timespec='seconds'),heartbeat_age_s=round(time.time()-heart['at'],2),cards=cards))
    out.update(no_remaining_leases=True,supervisor_unchanged=True,all_workers_supervised=True,one_context_per_gpu=True,foreign=False)
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
