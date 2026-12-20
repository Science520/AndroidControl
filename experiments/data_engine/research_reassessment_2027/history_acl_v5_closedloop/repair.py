"""One separate infrastructure check on a fresh emulator. Reuse the original validation and policy."""
from queue_aw import *
def checked(seed,session_name):
    old=(P/'current').read_text()
    check()
    assert not (P/f'live-{seed}').exists()
    sp.run(['tmux','new-session','-d','-s',session_name,'-c',str(A),
        f'nice -n 10 bash recovery_boot.sh >private/reboot-{seed}.log 2>&1'],check=True)
    for _ in range(150):
        if (P/'current').read_text()!=old:break
        if not session(session_name):raise RuntimeError('boot failed')
        time.sleep(2)
    else:raise TimeoutError('no unique AVD')
    path=P/f'check-repair-{seed}.log'
    try:
        time.sleep(10)
        rc=run(['bash','recovery_check.sh'],path,4800)
        if rc:raise RuntimeError('recovery preflight failed')
        start,=[json.loads(l) for l in path.read_text().splitlines() if l.startswith('{"utc":') and '"stage": "start"' in l]
        report=json.dumps(verify(P/start['directory']),indent=2)+'\n'
        (A/'reset_summary.json').write_text(report)
        (P/f'reset-{seed}.json').write_text(report)
        log('recovery resets verified',seed=seed)
        return run(['bash','live.sh','5101'],P/'cpu.log',28800) if seed==5101 else gpu_stage()
    finally:
        stop_avd(session_name,seed)
def retry():
    assert __debug__ and not os.getenv('AW_GPU')
    os.chdir(A)
    owner=(P/'owner.lock').open('a')
    fcntl.flock(owner,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert (P/'queue.exit').read_text().strip()=='1'
    log('isolated launcher recovery')
    rc=checked(5101,'ac-aw-recovery')
    if rc not in (0,2) or not read(P/'live-5101/summary.json')['scored']:
        raise RuntimeError('no scored CPU pilot')
    log('waiting for clean managed GPU handoff')
    while True:
        check()
        v=read(V/'status.json')
        if time.time()>v['deadline_unix']+3600:raise TimeoutError('v5 handoff')
        mark=V/('wide.exit' if (V/'wide.armed').exists() else 'follow.exit')
        if v['state']=='DONE' and mark.is_file():
            assert mark.read_text().strip()=='0' and v['cleanup_verified'] and v['holders_ok'] and not v['active_leases']
            assert v['gpu_hours']+3.5<=120 and v['charged_sequences']+400<=500000
            break
        time.sleep(30)
    second=checked(5102,'ac-aw-recovery-2')
    assert second in (0,2)
    log('DONE' if rc==second==0 else 'PARTIAL',cpu=rc,gpu=second)
if __name__=='__main__':
    monitor=threading.Thread(target=pulse,daemon=True)
    monitor.start()
    try:retry()
    except BaseException as e:
        log('STOPPED',reason=str(e))
        raise
    finally:
        done.set()
        monitor.join(15)
