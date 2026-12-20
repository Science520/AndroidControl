"""5102 runs once per condition. CPU preflights overlap the previous GPU lease."""
from queue_aw import *
from dual_preflight import devices,lane,out,digest,session as clone_name
from concurrent.futures import ThreadPoolExecutor

def atom(p,v):
    t=p.with_suffix('.tmp')
    t.write_text(json.dumps(v,indent=2)+'\n')
    t.replace(p)

def claim():
    check()
    prev=read(P/'status.json')
    assert __debug__ and not os.getenv('AW_GPU')
    assert prev['phase']=='waiting for clean managed GPU handoff' and time.time()-prev['at']<40
    assert session('ac-aw-repair') and not (P/'repair.exit').exists()
    assert read(V/'status.json')['phase']=='exword1-1' and not (V/'wide.exit').exists()
    assert not (P/'live-5102').exists() and read(P/'live-5101/summary.json')['scored']==16
    assert all(session(clone_name(i)) and (lane(i)/'manifest.json').exists() for i in devices)
    token=out/'planned-handoff'
    with token.open('x') as f:f.write('Only the old waiting process, before any 5102 policy call\n')
    os.link(token,P/'STOP')
    stamp=token.stat().st_mtime_ns
    for _ in range(80):
        if (P/'repair.exit').exists() and not session('ac-aw-repair'):break
        time.sleep(1)
    else:raise TimeoutError('previous queue still present')
    assert 'InterruptedError: STOP requested' in (P/'repair.log').read_text()
    assert (P/'STOP').samefile(token) and token.stat().st_mtime_ns==stamp
    owner=(P/'owner.lock').open('a')
    fcntl.flock(owner,fcntl.LOCK_EX|fcntl.LOCK_NB)
    (P/'STOP').rename(out/'handoff-receipt')
    return owner

def wait_ready():
    log('5102 parallel emulator checks, waiting for verified v5 exit')
    while True:
        check()
        v=read(V/'status.json')
        if time.time()>v['deadline_unix'] or v['state'] in ('BLOCKED','RECOVERY_REQUIRED','STOPPED'):
            raise RuntimeError('v5 unavailable')
        mark=V/'wide.exit'
        if mark.exists():
            assert mark.read_text().strip()=='0' and v['state']=='DONE'
            assert v['cleanup_verified'] and v['holders_ok'] and v['active_leases']==0
            assert v['gpu_hours']+3.5<=120 and v['charged_sequences']+400<=500000
            if all((lane(i)/'preflight.exit').exists() for i in devices):break
        time.sleep(8)
    good=[]
    for i in devices:
        d=lane(i)
        if (d/'preflight.exit').read_text().strip()!='0':
            log('clone failed preflight',gpu=i)
            continue
        assert session(clone_name(i))
        for f,(_,h) in read(d/'manifest.json')['sources'].items():assert digest(d/f)==h
        evidence=read(d/'reset_summary.json')
        assert verify(d/'private'/evidence['run'])==evidence
        good.append(i)
    if not good:raise RuntimeError('no clone met the reset criteria')
    if len(good)==1:
        # Preserve every scheduled cell if one clone fails before policy launch.
        d=lane(good[0])
        (d/'complete.py').write_text((A/'episodes.py').read_text().replace("'gpu3' if gpu",f"'gpu{good[0]}' if gpu"))
        (d/'complete.sh').write_text((d/'live.sh').read_text().replace('episodes.py','complete.py'))
    atom(out/'allocation.json',dict(gpus=good,tasks={i:devices[i][2] if len(good)==2 else 'both' for i in good},start=time.time()))
    return good

def validate(rows):
    expected={(t[2],a,c) for t in devices.values() for a in ('fixed','all_four') for c in ('Haab','Hkab','Taab','Tkab')}
    assert len(rows)==16 and all(r['seed']==5102 for r in rows)
    assert {(r['task'],r['arm'],r['cell']) for r in rows}==expected
    assert all(r['reward'] in (0,1,None) for r in rows)
    return dict(seed=5102,planned=16,scored=sum(r['reward'] is not None for r in rows),
                successes=sum(r['reward']==1 for r in rows),infra_failed=sum(r['reward'] is None for r in rows))
def execute(good):
    root=P/'live-5102'
    root.mkdir(mode=0o700)
    with lockfile.open('a') as owner:
        fcntl.flock(owner,fcntl.LOCK_EX|fcntl.LOCK_NB)
        check()
        snapshot('holder-before-5102')
        nv.nvmlInit()
        reg=read(D/'private/current.json')['gpus']
        ids={i:reg[i]['uuid'] for i in good}
        prior={}
        for i in good:
            handle=nv.nvmlDeviceGetHandleByIndex(i)
            assert nv.nvmlDeviceGetUUID(handle)==ids[i]
            worker,=nv.nvmlDeviceGetComputeRunningProcesses(handle)
            prior[i]=worker.pid
        def dispatch(i):
            d=lane(i)
            started=time.time()
            try:
                return run(['bash',str(d/('live.sh' if len(good)==2 else 'complete.sh')),'5102'],
                           P/f'gpu{i}.log',6000 if len(good)==2 else 10800,{'AW_GPU':ids[i]})
            finally:
                h=nv.nvmlDeviceGetHandleByIndex(i)
                for _ in range(30):
                    if ([p.pid for p in nv.nvmlDeviceGetComputeRunningProcesses(h)]==[prior[i]]
                            and nv.nvmlDeviceGetUtilizationRates(h).gpu>0):break
                    time.sleep(1)
                else:raise RuntimeError(f'GPU {i} original holder unverified')
                atom(d/'receipt.json',dict(gpu=i,holder_preserved=True,seconds=time.time()-started))
                log('individual holder verified',gpu=i)
        try:
            with ThreadPoolExecutor(max_workers=len(good)) as pool:
                results=list(pool.map(dispatch,good))
            assert all(rc in (0,2) for rc in results)
        finally:
            snapshot('holder-after-5102')
    rows=[]
    for i in good:
        d=lane(i)/'private/live-5102'
        group=read(d/'episodes.json')
        if len(good)==2:assert all(r['task']==devices[i][2] for r in group)
        for r in group:
            f=d/(r['task']+'-'+r['arm']+'-'+r['cell'])
            assert f.is_dir()
            (root/f.name).symlink_to(f,target_is_directory=True)
        rows.extend(group)
    result=validate(rows)
    result.update(decodes=sum(read(lane(i)/'private/live-5102/summary.json')['decodes'] for i in good),
                  gpu_hours=sum(read(lane(i)/'receipt.json')['seconds'] for i in good)/3600)
    assert result['decodes']<=192 and result['gpu_hours']<=3.5
    atom(root/'episodes.json',rows)
    atom(root/'summary.json',result)
    return result
def main():
    os.chdir(A)
    owner=claim()
    monitor=threading.Thread(target=pulse,daemon=True)
    monitor.start()
    try:
        result=execute(wait_ready())
        log('DONE' if result['scored']==16 else 'PARTIAL',**result)
    except BaseException as e:
        log('STOPPED',reason=str(e))
        raise
    finally:
        done.set()
        monitor.join(15)
        for i in devices:
            if session(clone_name(i)) and (lane(i)/'preflight.exit').exists():
                with (lane(i)/'stop.log').open('a') as f:
                    sp.run(['bash','stop.sh'],cwd=lane(i),stdout=f,stderr=sp.STDOUT,timeout=60,check=True)
if __name__=='__main__':main()
