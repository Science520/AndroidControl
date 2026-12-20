from wide_guard import *
from allocation5 import allocation
import signal,threading,traceback
stop=Q/'STOP_AFTER_PHASE'
ledger=Q/'budget.jsonl'
status=Q/'status.json'
deadline=min(int((Q/'start').read_text())+72*3600,1798624800)
def append(f,x):
    with f.open('a') as fp:fp.write(dump(dict(utc=now(),**x))+'\n');fp.flush();os.fsync(fp.fileno())
def totals(path=ledger):
    b={}
    if path.exists():
        for z in records(path):
            name=z['name']
            if 'reserve' in z:
                assert name not in b
                b[name]=[z['req'],z['train'],z['reserve'],False]
            else:
                assert not b[name][3]
                b[name][2:]=[z['actual'],True]
    if 'probea0-1' in b:
        r=b['probea0-1']
        assert r[0]==6648 and r[3] and abs(r[2]-.24502384715610082)<1e-8
        r[0]=768  # settle only after the verified interrupted lease, see AMENDMENT
    return b
def allow(t,r,e,h,delay,end,flag,ph):
    if flag or time.time()+delay+21600>=end:return False
    first=ph.startswith('probe')
    for subset,limits in [(list(t.values()),(196000,210000,42)),
                          ([v for k,v in t.items() if k.startswith('probe')==first],
                           (51000,0,6) if first else (145000,210000,36))]:
        if any(sum(v[i] for v in subset)+x>limits[i] for i,x in enumerate((r,e,h))):return False
    return True
def resume_case(t,name):
    return 'new' if name not in t else 'verify' if t[name][3] else 'recover'
def start():
    owner=lock(Q/'owner.lock')
    assert subprocess.check_output(['tmux','display-message','-p','-t',SESSION4,'#S'],text=True).strip()==SESSION4
    assert not any(k in os.environ for k in ('GUI_GPU_LEASE','SELECTIVE_FAST','SELECTIVE_GRACE','SELECTIVE_FAKE_DIR','PYTHONOPTIMIZE','CUDA_VISIBLE_DEVICES','NVIDIA_VISIBLE_DEVICES'))
    assert not status.exists() or read(status)['state'] not in ['DONE','RECOVERY_REQUIRED']
    assert all(x[3] for x in totals().values())
    for sig in (signal.SIGTERM,signal.SIGINT):signal.signal(sig,lambda *_:stop.touch())
    st=dict(state='PREPARING',phase='development',driver_session=SESSION4,detach_ready=False,cleanup_verified=False,handoff_id='',deadline_unix=deadline)
    mu=threading.RLock();finish=threading.Event()
    active=None
    def pulse(**updates):
        with mu:
            st.update(updates)
            try:ok,n=check_health(active)
            except Exception:ok,n=False,-1
            t=totals()
            st.update(holders_ok=bool(ok),heartbeat_unix=time.time(),active_leases=n,rows_done=sum(v[0]+v[1] for v in t.values() if v[3]),rows_planned=sum(v[0]+v[1] for v in t.values()),charged_sequences=sum(v[0] for v in t.values()),training_exposures=sum(v[1] for v in t.values()),gpu_hours=sum(v[2] for v in t.values()))
            put(status,st)
    def loop():
        while not finish.wait(4):pulse()
    pulse()
    threading.Thread(target=loop,daemon=True).start()
    try:
        for _ in range(20):
            if check_health()==(True,0):break
            time.sleep(1)
        pre(Q,'wide_entry')
        pulse(cleanup_verified=True)
        while True:
            if stop.exists() or time.time()>deadline:
                pre(Q,'stop')
                put(W/'PARTIAL.md','Stopped at a safe boundary. See private/status.json and private/budget.jsonl. No pending lease.\n')
                pulse(state='STOPPED',detach_ready=False);break
            if (Q/'finish.json').exists():
                pre(Q,'terminal')
                pulse(state=read(Q/'finish.json')['state'],phase='closed',detach_ready=False);break
            todo=[p for p in sorted(Q.glob('dispatch.*.json')) if not (Q/(p.name+'.done')).exists()]
            if not todo:time.sleep(2);continue
            p=todo[0];z=read(p);ph=z['name'];k=z['attempt'];name=f'{ph}-{k}'
            d=Q/name;sp=jobs(ph,k)
            assert k in (1,2) and resume_case(totals(),name)=='new'
            assert k==1 or read(Q/f'{ph}-1/audit.json')['success']==False
            indices=[j['gpu_index'] for j in sp['jobs']]
            assert 1<=len(set(indices))==len(indices)==sp['max_parallel']<=4
            assert set(indices)<=set(sp['allowed_gpu_indices'])
            assert sp['allowed_gpu_indices'] in ([0,1,2],[0,1,2,3]) and all(j['memory_gib']==40 for j in sp['jobs'])
            assert all(digest(W/f)==h for f,h in z['hashes'].items())
            assert allocation()==read(V/'private/allocation.json')
            d.mkdir()
            pre(d,'before')
            assert allocation()==read(V/'private/allocation.json') and check_health()==(True,0)
            delay=sp['lease_timeout_seconds']+300
            reserve=delay*len(sp['jobs'])/3600
            if stop.exists():continue
            assert allow(totals(),z['req'],z['train'],reserve,delay,deadline,False,ph)
            rel=Path('experiments/gui_factory/leases')/('acl7-'+name+'-'+uuid.uuid4().hex[:10])
            put(d/'lease',str(rel)+'\n',True);put(d/'wrapper.log','v5 lease '+str(rel)+'\n',True)
            put(d/'launch.json',dict(z,phase=ph),True)
            with mu:
                append(ledger,dict(name=name,req=z['req'],train=z['train'],reserve=reserve))
                active=ROOT/rel
                pulse(state='RUNNING',phase=name,cleanup_verified=False)
            log('dispatch',name,z['req'],z['train'])
            try:
                with (d/'controller.log').open('xb') as f:
                    rc=subprocess.run([REVIEW,'-Bu',MAN,'run','--directory',rel,Q/f'{name}.spec'],env=maskenv(False),stdout=f,stderr=subprocess.STDOUT).returncode
                put(d/'v5.exit',rc,True)
            finally:
                pulse(phase='verify '+name)
                ok=restored(d)
            startat=datetime.datetime.fromisoformat(read(active/'lease.json')['at']).timestamp()
            with mu:
                append(ledger,dict(name=name,actual=(time.time()-startat)*len(sp['jobs'])/3600))
                active=None
                pulse(cleanup_verified=True,phase='audited '+name,state='PREPARING')
            put(Q/(p.name+'.done'),dict(ok=ok),True)
            if not ok:log('technical failure',name)
    except BaseException:
        traceback.print_exc()
        pulse(state='RECOVERY_REQUIRED' if active else 'BLOCKED',detach_ready=False)
        raise
    finally:
        finish.set();pulse()
if __name__=='__main__':start()
