"""Arm only at qfit2. Let the existing controller release all GPUs and exit on its own."""
from wide_batch import *
import shlex
def session(name):
    return subprocess.run(['tmux','has-session','-t','='+name],stderr=subprocess.DEVNULL).returncode==0
def ready():
    assert __debug__ and Path.cwd()==ROOT
    assert not any(k in os.environ for k in ('GUI_GPU_LEASE','SELECTIVE_FAST','SELECTIVE_GRACE','SELECTIVE_FAKE_DIR','PYTHONOPTIMIZE','CUDA_VISIBLE_DEVICES','NVIDIA_VISIBLE_DEVICES'))
    assert allocation()==read(V/'private/allocation.json')
    assert all(session(k) for k in (SESSION4,'ac-v5-follow','ac-v5-replication','ac-acl-v5-watch'))
    assert not any((Q/k).exists() for k in ['STOP_AFTER_PHASE','wide.armed','finish.json','witness.stop','replication.exit','follow.exit','dispatch.qfit3-1.json','dispatch.ttech501-1.json','wide.exit'])
    state=read(status)
    assert state['state']=='RUNNING' and state['phase']=='qfit2-1' and state['holders_ok'] and state['active_leases']==1
    assert time.time()-state['heartbeat_unix']<25
    assert check_health(ROOT/(Q/'qfit2-1/lease').read_text().strip())==(True,1)
    assert 'PASS 10 adapters' in (Q/'wide-test.log').read_text()
    sealed(W/'TRAIN_LOCK_q.json')
    assert sum(a[1] for a in totals().values())==476980
    assert not (W/'PARTIAL.md').exists()
def handoff():
    owner=lock(Q/'wide.lock')
    ready()
    marker=Q/'wide.armed'
    files=list(W.glob('wide_*.py'))+[W/'FOUR_GPU.md',W/'TRAIN_LOCK_q.json',MAN]
    put(marker,dict(phase='qfit2-1',utc=now(),hashes={os.path.relpath(f,W):digest(f) for f in files}),True)
    os.link(marker,stop)
    sig=stop.stat().st_mtime_ns
    log('handoff queued after qfit2-1. Current jobs continue under original controller.')
    while True:
        state=read(status)
        assert stop.samefile(marker) and stop.stat().st_mtime_ns==sig and not (Q/'CANCEL_WIDE').exists()
        assert state['state'] not in ('BLOCKED','RECOVERY_REQUIRED','DONE')
        if state['state']=='STOPPED' and not session(SESSION4):break
        assert time.time()-state['heartbeat_unix']<90 and time.time()<deadline-21600
        time.sleep(10)
    assert state['holders_ok'] and state['cleanup_verified'] and not state['active_leases']
    assert all(v[3] for v in totals().values())
    assert all(read(Q/name/'audit.json')['success'] and read(Q/name/'audit.json')['verified'] for name in totals())
    assert read(Q/'dispatch.qfit2-1.json.done')['ok']
    assert not any(not (Q/(p.name+'.done')).exists() for p in Q.glob('dispatch.*.json'))
    assert session('ac-acl-v5-watch') and not session('ac-v5-replication') and not session('ac-v5-follow')
    assert (Q/'replication.exit').is_file() and (Q/'follow.exit').is_file()
    assert allocation()==read(V/'private/allocation.json')
    sealed(marker)
    sealed(W/'TRAIN_LOCK_q.json')
    pre(Q,'wide_boundary')
    assert not (Q/'CANCEL_WIDE').exists() and stop.samefile(marker) and stop.stat().st_mtime_ns==sig
    (W/'PARTIAL.md').rename(Q/'three-card-boundary.md')
    stop.rename(Q/'three-card-boundary.request')
    log('prior batch verified, starting four-card driver')
    cmd='umask 077; ulimit -c 0; export PATH='+shlex.quote(os.environ['PATH'])+'; exec '+shlex.join([sys.executable,'-Bu',str(W/'wide_flow.py')])+' >>'+shlex.quote(str(Q/'flow.log'))+' 2>&1'
    subprocess.run(['tmux','new-session','-d','-s',SESSION4,'-c',str(ROOT),cmd],check=True)
    for _ in range(150):
        time.sleep(2)
        assert session(SESSION4)
        v=read(status)
        if v['state']=='PREPARING' and v['cleanup_verified'] and v['holders_ok']:break
    else:raise RuntimeError('new driver preflight pending')
    finish()
if __name__=='__main__':
    if sys.argv[1:]==['check']:ready();log('handoff preflight passed')
    elif sys.argv[1:]==['arm']:handoff()
    else:raise ValueError('expected check or arm')
