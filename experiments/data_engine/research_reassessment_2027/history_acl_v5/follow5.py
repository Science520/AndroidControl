"""Finish the approved, fixed v5 schedule after the 9B queue exits. Never retry a failed lease."""
from cycle import *
import csv
def script(file,*args,which=None):
    log('post phase',file,*args)
    env=cpu_env(which=='q') if which else dict(os.environ)
    if which=='q':env['PYTHONPATH']=str(Q/'peft9')
    py=PY9 if which=='q' else PY if which else sys.executable
    subprocess.run([py,'-Bu',W/file,*map(str,args)],cwd=ROOT,env=env,check=True)
def safe():
    check()
    state=read(status)
    assert state['cleanup_verified'] and state['holders_ok'] and state['active_leases']==0
    assert check_health()==(True,0)
    assert all(x[3] for x in totals().values())
    assert all(read(Q/name/'audit.json')['success'] for name in totals())
def select_n():
    # Worst case includes the novel key, constrained decoding and setup.
    n0=2*(sum(len(read(Q/x)) for x in ['controls','noveldev','empty','novel'])+256)
    for n in (562,128):
        rows=160*n+n0
        work=1.25*(rows*.40/3600+1.0)
        duration=int(3600*work/2)+1800
        if allow(totals(),rows,0,work,duration,deadline,False):
            return n
    return 0
def follow():
    owner=lock(Q/'follow.lock')
    while not (Q/'replication.exit').is_file():
        check()
        time.sleep(30)
    assert (Q/'replication.exit').read_text().strip()=='0'
    safe()
    assert read(W/'TRAIN_LOCK_q.json')['model']=='q'
    assert len(read(W/'EVAL_LOCK_q.json')['order'])==10
    sealed(W/'TRAIN_LOCK_q.json')
    sealed(W/'EVAL_LOCK_q.json')
    script('ledger5.py','final')
    if read(W/'EVAL_LOCK_q.json')['gate_passed']:
        assert read(Q/'q.completed')['n']==5
        script('recheck.py','q',which='q')
        script('stats5.py','q')
        script('verify_panel.py','q')
    else:
        assert not (Q/'q.completed').exists()
        log('9B family failed at least one gate, no N inference or selection')
    safe()
    # A GUI-specific interface pilot is development only.
    if allow(totals(),2448,6632,10.,34000,deadline,False):
        script('cycle.py','development','t')
    else:log('UI-TARS pilot deferred for resource limits')
    safe()
    if allow(totals(),63392,0,5.1,10100,deadline,False):
        script('tests5.py')
        script('free5.py',which='s')
    else:log('path tests deferred for resource limits')
    safe()
    n=select_n()
    if n:
        script('extras.py',n)
        script('supp.py','parse',which='s')
        script('supp.py','summarize')
    else:log('wording deferred for resource limits')
    safe()
    script('ledger5.py','final')
    safe()
    put(Q/'finish.json',dict(state='DONE'),True)
    for _ in range(120):
        if read(status)['state']=='DONE':
            assert read(status)['holders_ok'] and read(status)['cleanup_verified']
            assert check_health()==(True,0)
            (Q/'witness.stop').touch()
            log('queue closed with four holders, original monitor retained')
            return
        time.sleep(2)
    raise RuntimeError('terminal snapshot pending')
if __name__=='__main__':follow()
