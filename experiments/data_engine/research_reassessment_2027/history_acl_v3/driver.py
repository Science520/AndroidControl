"""Single named tmux owner, surviving SSH disconnects, with independent live heartbeat."""
from v3 import *
import threading,traceback,re,signal
from progress import tail
def check_health(workdir=None):
    w=tail(P/'witness.jsonl')
    ledger=read(MAN.parent/'private/allocations.json')
    healthy=bool(w.get('supervisor') and w.get('original') and w['age']<20 and time.time()-w['at']<5 and len(w['cards'])==4)
    uu=read(D0/'private/current.json')['gpus']
    for c in w['cards']:
        healthy &= bool(c['sup'] and c['ctx'] and c['st'] not in (None,'t','Z'))
        rec=ledger.get(uu[c['i']]['uuid'])
        if rec:
            healthy &= bool(workdir and Path(rec['directory']).resolve()==workdir.resolve() and rec['job']==c['job'] and rec['job'].startswith('acl3_') and c['contexts'] in (1,2))
        else:
            healthy &= not c['job'] and c['contexts']==1 and c['st']!='T' and c['u']>0
    return healthy,len({r['lease_id'] for r in ledger.values()})
class Status:
    def __init__(self):
        self.finished=threading.Event()
        self.mu=threading.RLock()
        self.path=None
        self.base=0
        self.data=dict(state='PREPARING',phase='bootstrap',driver_session=SESSION,rows_done=0,rows_planned=0,charged_sequences=0,detach_ready=False,cleanup_verified=False,deadline_unix=read(P/'control/start.json')['deadline_unix'])
    def pulse(self,**updates):
        with self.mu:
            self.data.update(updates)
            try:
                ok,n=check_health(self.path)
                if self.path:
                    target=0
                    for f in (self.path/'jobs').glob('*.log'):
                        with f.open('rb') as fp:
                            fp.seek(max(0,f.stat().st_size-4096))
                            t=fp.read().decode(errors='replace')
                        a=re.findall(r'rows (\d+) of ',t)
                        target+=(int(a[-1]) if a else 0)+7*int('fixture 7' in t)
                    self.data['rows_done']=max(self.data['rows_done'],self.base+target)
            except Exception:
                ok,n=False,1
                traceback.print_exc()
            self.data.update(heartbeat_unix=time.time(),holders_ok=bool(ok),active_leases=n)
            if self.path and (self.path/'lease.json').exists() and not (self.path/'released.json').exists():self.data['active_leases']=max(n,1)
            put(P/'status.json',self.data)
    def loop(self):
        while not self.finished.wait(3):
            try:self.pulse()
            except Exception:traceback.print_exc()
    def start(self):
        self.pulse()
        threading.Thread(target=self.loop,daemon=True).start()
def main():
    owner=lock(P/'owner.lock')
    assert subprocess.check_output(['tmux','display-message','-p','-t',SESSION,'#S'],text=True).strip()==SESSION
    assert all(k not in os.environ for k in ('GUI_GPU_LEASE','SELECTIVE_FAST','SELECTIVE_GRACE','SELECTIVE_FAKE_DIR','PYTHONOPTIMIZE','CUDA_VISIBLE_DEVICES','NVIDIA_VISIBLE_DEVICES'))
    if (P/'status.json').exists():assert read(P/'status.json')['state']!='DONE'
    st=Status();st.start()
    def stop(*args):(P/'STOP_AFTER_PHASE').touch()
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    try:
        log('driver acquired',SESSION,os.getpid())
        while not (P/'go.json').exists():
            if time.time()>st.data['deadline_unix'] or (P/'STOP_AFTER_PHASE').exists():
                with (P/'early_final.json').open('w') as out:subprocess.run([sys.executable,'-Bu',str(D0/'snapshot.py')],stdout=out,check=True)
                put(F/'REPORT.md','# Preparation stopped\n\nNo v3 lease started. Final snapshot passed.\n')
                st.pulse(state='STOPPED',cleanup_verified=True)
                return
            time.sleep(2)
        from cycle import run
        run(st)
    except BaseException:
        traceback.print_exc()
        st.pulse(state='RECOVERY_REQUIRED' if st.path or not st.data['cleanup_verified'] else 'BLOCKED',detach_ready=False)
        raise
    finally:
        st.finished.set()
        st.pulse()
if __name__=='__main__':main()
