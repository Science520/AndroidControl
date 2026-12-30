"""This migrated Kubernetes pod only. Never signal a scheduler, monitor, or unrelated job."""
from core import *
import signal, subprocess, collections, socket
def smi(query,kind='gpu',u=None):
    a=['nvidia-smi','--query-'+kind+'='+query,'--format=csv,noheader,nounits']
    if u:a+=['-i',u]
    return [r.split(', ') for r in subprocess.check_output(a,text=True,timeout=15).strip().splitlines()]
def proc(pid):
    return (Path('/proc')/str(pid)/'stat').read_text().split()
def contexts(u):
    return sorted(smi('pid,used_memory','compute-apps',u))
def holder(rec):
    pid=rec['pid']; d=Path('/proc')/str(pid)
    assert d.stat().st_uid==os.getuid() and proc(pid)[21]==rec['ticks']
    assert (d/'cgroup').read_bytes()==Path('/proc/self/cgroup').read_bytes()
    assert (d/'cmdline').read_bytes().rstrip(b'\0').split(b'\0')==[a.encode() for a in rec['argv']]
    return proc(pid)[2]
def verify(rec):
    assert holder(rec) in ('R','S','D')
    pid=rec['pid'];d=Path('/proc')/str(pid)
    assert 'kubepods' in (d/'cgroup').read_text()
    assert ('CUDA_VISIBLE_DEVICES='+str(rec['index'])).encode() in (d/'environ').read_bytes().split(b'\0')
    script=(d/'cwd'/rec['argv'][2]).resolve()
    assert script==A.parents[2]/'casual/code/gpu_keepalive.py'
    assert digest(script)=='798cbe58f65a7e0a55a8bec23fc45056372ee969784e18bd01cdc8925b15ca3a'
    assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()==rec['boot']
    assert socket.gethostname()==rec['host']
    assert smi('index,uuid,name,memory.total,power.limit,driver_version',u=rec['uuid'])==[rec['device']]
    fds=collections.Counter(os.readlink(f) for f in (d/'fd').iterdir() if f.exists())
    minor=rec['minor']
    assert fds['/dev/nvidia'+minor]>=18 and all(n<6 for k,n in fds.items() if k.startswith('/dev/nvidia') and k[-1].isdigit() and k!='/dev/nvidia'+minor)
    assert any(rec['uuid'] in p.read_text() and p.read_text().split('Device Minor:')[1].split()[0]==minor for p in Path('/proc/driver/nvidia/gpus').glob('*/information'))
    assert contexts(rec['uuid'])==rec['contexts']
def register():
    cards=[]
    for i,(pid,ticks,u,mem) in enumerate([(14001,'3265860165','GPU-f0fc9cec-3a44-2590-2b7d-0c0d0f7c06d3','964'),(75907,'3267430051','GPU-c2474c59-9fa2-006e-d1e2-b054d3024a2f','580')]):
        args='envs/niche-gpu/bin/python -I code/gpu_keepalive.py --target 0.85'+(' --n 4096 --phys 1' if i else '')
        dev,=smi('index,uuid,name,memory.total,power.limit,driver_version',u=u)
        assert int(dev[0])==i and 'A100' in dev[2] and int(dev[3])>80000
        rec=dict(index=i,host=socket.gethostname(),boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),pid=pid,ticks=ticks,argv=args.split(),uuid=u,minor=str(i),device=dev,contexts=contexts(u))
        assert len(rec['contexts'])==1 and rec['contexts'][0][1]==mem
        verify(rec);cards.append(rec)
    put(D/'assignment.json',cards)
    log('verified assigned single-holder cards',len(cards))
def restore(rec):
    if holder(rec)=='T':os.kill(rec['pid'],signal.SIGCONT)
    samples=[]
    for _ in range(60):
        time.sleep(1)
        samples.append(int(smi('utilization.gpu',u=rec['uuid'])[0][0]))
        if len(samples)>=3 and min(samples[-2:])>0 and contexts(rec['uuid'])==rec['contexts']:
            verify(rec)
            return dict(restored=stamp(),epoch=time.time(),device=rec['uuid'],same_identity=True,contexts_restored=True,util=samples)
    raise RuntimeError('could not verify holder return')
def watchdog(path):
    z=read(path/'intent.json')
    while not (path/'receipt.json').exists():
        try:
            v=proc(z['guard'])
            if v[21]!=z['ticks'] or v[2]=='Z':break
        except FileNotFoundError:break
        time.sleep(3)
    else:return
    put(path/'emergency.json',restore(z['card']))
def supervise(path):
    t=read(path/'task.json');rec=read(D/'assignment.json')[t['gpu']]
    assert t['assignment']==digest(D/'assignment.json') and t['run']==RUN
    lk=lock(P/(rec['uuid']+'.lock'))
    verify(rec)
    z=dict(guard=os.getpid(),ticks=proc(os.getpid())[21],card=rec,start=time.time(),task=digest(path/'task.json'))
    put(path/'intent.json',z)
    w=subprocess.Popen([sys.executable,'-Bu',__file__,'watch',str(path)],start_new_session=True)
    child=None;rc=None
    def stop(*a):raise InterruptedError
    signal.signal(signal.SIGTERM,stop)
    try:
        assert holder(rec) in ('R','S','D')
        os.kill(rec['pid'],signal.SIGSTOP)
        for _ in range(100):
            if holder(rec)=='T':break
            time.sleep(.05)
        assert holder(rec)=='T'
        assert contexts(rec['uuid'])==rec['contexts']
        with (path/'worker.log').open('x') as out:
            child=subprocess.Popen([sys.executable,'-Bu',B/'infer.py',str(path)],stdout=out,stderr=subprocess.STDOUT,env=dict(os.environ,CUDA_VISIBLE_DEVICES=rec['uuid']))
            samples=0;ever=False
            while child.poll() is None:
                assert holder(rec)=='T'
                procs=contexts(rec['uuid'])
                assert all(r in procs for r in rec['contexts']) and len(procs)<=2, 'unassigned CUDA context'
                if len(procs)==2:ever=True
                samples+=1
                assert time.time()-z['start']<36000
                try:child.wait(timeout=5)
                except subprocess.TimeoutExpired:pass
            rc=child.returncode
            assert rc==0 and ever,(rc,ever)
    finally:
        signal.signal(signal.SIGTERM,signal.SIG_IGN)
        if child and child.poll() is None:
            child.terminate()
            try:child.wait(timeout=20)
            except subprocess.TimeoutExpired:child.kill();child.wait()
        end=time.time()
        receipt=restore(rec)
        put(path/'receipt.json',dict(receipt,start=z['start'],end=end,exit_code=rc,checks=locals().get('samples',0)))
        w.wait(timeout=15)
        log('verified holder return',rec['index'],'worker exit',rc)
if __name__=='__main__':
    if sys.argv[1]=='register':register()
    else:{'watch':watchdog,'run':supervise}[sys.argv[1]](Path(sys.argv[2]))
