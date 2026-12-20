"""Detached development pilot. Never signal or modify a holder, training job, or v5 ledger."""
import json,os,time,subprocess as sp,sys,fcntl,signal,traceback,threading,contextlib
from pathlib import Path
import pynvml as nv
from verify_resets import verify

A=Path(__file__).resolve().parent
P=A/'private'
V=A.parent/'history_acl_v5/private'
D=A.parent/'history_dsw34193_20261215'
ROOT=A.parents[3]
lockfile=ROOT/'experiments/gui_factory/queue/factory_gpu.lock'
state={'phase':'startup','pid':os.getpid()}
done=threading.Event()

def log(stage,**details):
    state.update(phase=stage,updated=time.time())
    print(time.strftime('%FT%TZ',time.gmtime()),stage,json.dumps(details),flush=True)

def read(file):
    return json.loads(file.read_bytes())

def pulse():
    nv.nvmlInit()
    handles=[nv.nvmlDeviceGetHandleByIndex(i) for i in range(4)]
    while True:
        try:
            v=read(V/'status.json')
            tick=dict(state,at=time.time(),util=[nv.nvmlDeviceGetUtilizationRates(h).gpu for h in handles],
                      v5_phase=v['phase'],holders_ok_v5=v['holders_ok'],v5_state=v['state'])
            out=json.dumps(tick)+'\n'
            (P/'status.tmp').write_text(out)
            (P/'status.tmp').replace(P/'status.json')
            with (P/'heartbeat.jsonl').open('a') as f:f.write(out)
        except Exception:traceback.print_exc()
        if done.is_set():break
        done.wait(10)

def check():
    if (P/'STOP').exists():raise InterruptedError('STOP requested')

def run(cmd,path,seconds,extra=None):
    check()
    env=dict(os.environ,**(extra or {}))
    log('run '+path.name,timeout=seconds)
    with path.open('x') as f:
        child=sp.Popen(cmd,stdout=f,stderr=sp.STDOUT,env=env,start_new_session=True)
        try:
            end=time.monotonic()+seconds
            while child.poll() is None:
                check()
                if time.monotonic()>end:raise TimeoutError(path.name)
                time.sleep(4)
        finally:
            if child.poll() is None:
                os.killpg(child.pid,signal.SIGTERM)
                try:child.wait(timeout=25)
                except sp.TimeoutExpired:
                    os.killpg(child.pid,signal.SIGKILL)
                    child.wait()
        return child.returncode

def preflight(seed):
    for n in range(3):
        check()
        if seed==5101 and not n:
            log('watch initial AndroidWorld reset checks')
            while not (P/'preflight.exit').exists():
                check()
                if time.time()-(P/'preflight.log').stat().st_mtime>1800:break
                time.sleep(8)
            rc=int((P/'preflight.exit').read_text()) if (P/'preflight.exit').exists() else 1
            path=P/'preflight.log'
        else:
            time.sleep(30)
            path=P/f'check-{seed}-{n}.log'
            rc=run(['bash','android.sh'],path,4800)
        log('preflight exit',seed=seed,attempt=n,rc=rc)
        if rc==0:
            starts=[json.loads(l) for l in path.read_text().splitlines() if l.startswith('{"utc":') and '"stage": "start"' in l]
            result=verify(P/starts[0]['directory'])
            report=json.dumps(result,indent=2)+'\n'
            (A/'reset_summary.json').write_text(report)
            (P/f'reset-{seed}.json').write_text(report)
            log('verified all three resets',seed=seed)
            return
    raise RuntimeError('preflight did not pass')

def session(name):
    return sp.run(['tmux','has-session','-t','='+name],stderr=sp.DEVNULL).returncode==0

def stop_avd(name,seed):
    if not session(name):return
    with (P/f'stop-{seed}.log').open('a') as f:
        sp.run(['bash','stop.sh'],stdout=f,stderr=sp.STDOUT,timeout=60,check=True)
    for _ in range(60):
        if not session(name):return
        time.sleep(1)
    raise RuntimeError('AVD shutdown pending')

def wait_for_v5():
    log('waiting for v5 completion and verified release')
    while True:
        check()
        v=read(V/'status.json')
        if time.time()>v['deadline_unix']+3600:raise TimeoutError('v5 handoff')
        if v['state']=='DONE' and (V/'follow.exit').is_file():
            assert v['cleanup_verified'] and v['holders_ok'] and not v['active_leases']
            assert (V/'follow.exit').read_text().strip()=='0'
            assert v['gpu_hours']+3.5<=120 and v['charged_sequences']+400<=500000
            return
        time.sleep(30)

def snapshot(tag):
    for i in range(3):
        x=sp.run([sys.executable,'-Bu',str(D/'snapshot.py')],capture_output=True,timeout=60)
        if x.returncode==0:
            info=json.loads(x.stdout)
            assert info['one_context_per_gpu'] and info['no_remaining_leases'] and info['supervisor_unchanged']
            (P/(tag+'.json')).write_bytes(x.stdout)
            return
        print(tag,'snapshot retry',i,x.stderr[-200:],flush=True)
        time.sleep(10)
    raise RuntimeError('holder check failed '+tag)

def gpu_stage():
    # Same exclusive factory lock as v5. GPU 3 shares compute with its original holder.
    # No stop/continue signals, no extra training and no changes to leases.
    with lockfile.open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        snapshot('holder-before')
        uid=read(D/'private/current.json')['gpus'][3]['uuid']
        nv.nvmlInit()
        assert nv.nvmlDeviceGetHandleByUUID(uid)==nv.nvmlDeviceGetHandleByIndex(3) or nv.nvmlDeviceGetUUID(nv.nvmlDeviceGetHandleByIndex(3))==uid
        try:
            return run(['bash','live.sh','5102'],P/'gpu3.log',10800,{'AW_GPU':uid})
        finally:
            snapshot('holder-after')
            log('verified holder after GPU 3 phase')

def main():
    assert __debug__ and not os.getenv('AW_GPU')
    os.chdir(A)
    owner=(P/'owner.lock').open('a')
    fcntl.flock(owner,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert not (P/'live-5101').exists()
    cpu=1
    try:
        preflight(5101)
        cpu=run(['bash','live.sh','5101'],P/'cpu.log',28800)
        log('CPU pilot exit',rc=cpu)
    finally:
        stop_avd('ac-aw-boot',5101)
    if cpu not in (0,2) or not read(P/'live-5101/summary.json')['scored']:
        raise RuntimeError('no usable CPU pilot')
    wait_for_v5()
    check()
    assert not session('ac-aw-boot') and not session('ac-aw-check')
    old=(P/'current').read_text()
    log('boot second isolated AVD for GPU 3')
    sp.run(['tmux','new-session','-d','-s','ac-aw-second','-c',str(A),
            'nice -n 15 bash boot.sh >private/boot2.log 2>&1'],check=True)
    for _ in range(120):
        if (P/'current').read_text()!=old:break
        time.sleep(2)
    else:raise RuntimeError('no new clone')
    try:
        preflight(5102)
        gpu=gpu_stage()
    finally:
        stop_avd('ac-aw-second',5102)
    if gpu not in (0,2):raise RuntimeError('GPU pilot error')
    log('DONE' if cpu==gpu==0 else 'PARTIAL',cpu=cpu,gpu=gpu)

if __name__=='__main__':
    monitor=threading.Thread(target=pulse,daemon=True)
    monitor.start()
    try:main()
    except BaseException as e:
        log('STOPPED',reason=str(e))
        raise
    finally:
        done.set()
        monitor.join(15)
