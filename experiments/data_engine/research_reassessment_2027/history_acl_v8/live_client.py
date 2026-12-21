from driverQ import *
from live_guard import check_health,check_history,restored,coverage,pre
from live_route import run
def start_control():
    assert not read(MAN.parent/'private/allocations.json') and not stop.exists()
    subprocess.run(['bash',W/'live_start.sh'],check=True)
    for i in range(100):
        time.sleep(3)
        assert not stop.exists()
        if status.exists() and read(status)['cleanup_verified'] and read(status)['holders_ok']:return
    raise RuntimeError('entry audit failed')
def close_control():
    put(Q/'finish.json',dict(state='DONE'),True)
    for i in range(100):
        time.sleep(3)
        if read(status)['state']=='DONE':break
    z=read(status)
    assert z['state']=='DONE' and z['holders_ok'] and z['cleanup_verified'] and not z['active_leases']
    (Q/'witness.stop').touch()
    report=coverage()
    assert len(report['jobs'])==sum(read(p)['receipts'] for p in Q.glob('*-1/audit.json'))
    put(W/'restoration8.json',dict(displaced_standby_exit_utc='2026-12-21T13:08:50Z',registered_supervisor_faults=0,conservative_wave='cref1-1',verified=len(report['jobs']),gpu_hours=z['gpu_hours'],cards=report['cards'],max_gap=report['max_gap']))
def doC():
    m=read(W/'manifestQ.json')['hashes']
    assert inputsQ()==m
    frozen={**read(W/'manifest.json')['hashes'],**m}
    _,_,init=inventory()
    names=[]
    for ph,ts,timeout in queue():
        for u in ts:
            files=[Path(u['inference'])]
            if u['n']:files+=[Q/f"{u['seed']}.train",Q/f"{u['seed']}.plans",ROOT/u['fork']/'state.pt',ROOT/u['fork']/'adapter_model.safetensors']
            else:files+=[ROOT/u['adapter']/k for k in ['adapter_config.json','adapter_model.safetensors']]
            assert all(digest(f)==frozen[os.path.relpath(f,W)] for f in files)
        d=run(ph,ts,timeout,extra=[W/k for k in ('manifestQ.json','AMENDMENT8.md','driverQ.py','batchesQ.py','parseQ.py','independentQ.py','analyzeQ.py','sectionsQ.py')])
        auditfit(d)
        for j,t in read(d/'launch.json')['tasks'].items():
            if t['n']:assert read(d/j/'fit.json')['init']==init[t['seed']]
        names.append(d.name);log('audited',d.name)
    settle('c')
    assert inputsQ()==m
    subprocess.run(['bash',W/'offline5.sh','parseQ.py',*names],check=True)
    subprocess.run(['bash',W/'offline5.sh','independentQ.py','186470',*names],check=True)
    subprocess.run([sys.executable,'-Bu',W/'analyzeQ.py','C',*names],check=True)
    review('C')
def doD():
    put(Q/'bc.done',dict(utc=now()),True)
    for i in range(720):
        if (Q/'d.ready').is_file():break
        assert not stop.exists() and time.time()<deadline-21600
        time.sleep(30)
    assert (Q/'d.ready').is_file()
    commit('manifestD.json')
    subprocess.run([sys.executable,'-Bu',W/'live_D.py'],check=True)
    settle('d')
    close_control()
    review('D')
    log('all stages closed')
def recover():
    owner=lock(Q/'driver.lock')
    commit('manifestRecovery.json')
    assert inputsQ()==read(W/'manifestQ.json')['hashes']
    for k,h in read(W/'manifestRecovery.json').items():assert digest(W/k)==h
    assert allocation()==read(V/'private/allocation.json')
    assert check_health()==(True,0)
    check_history(list(records(Q/'witness.jsonl')))
    d=Q/'cref1-1'
    assert read(status)['state']=='RECOVERY_REQUIRED' and read(status)['active_leases']==0
    assert stop.exists() and read(d/'v5.exit')==0 and read(d/'verify.json')['verified']
    assert 'alive(old' in (d/'after.json').read_text()
    assert [k for k,v in totals().items() if not v[3]]==[d.name]
    assert not list(Q.glob('dispatch.cref2*'))
    out=Q/'recovery';out.mkdir()
    for f in [*Q.glob('wide_entry.*'),Q/'driverQ.log',Q/'driverQ.exit',ledger,status,Q/'flow.log',*d.glob('verify.*'),*d.glob('after.*')]:
        shutil.copy2(f,out/f.name)
    meta=read(d/'launch.json')
    assert all(digest(W/f)==h for f,h in meta['hashes'].items())
    auditfit(d)
    assert restored(d)
    assert check_health()==(True,0)
    append(ledger,dict(name=d.name,actual=totals()[d.name][2],conservative='full reservation due to interrupted auxiliary check'))
    put(Q/'dispatch.cref1-1.json.done',dict(ok=True),True)
    log('reverified without replay',d.name)
    status.rename(out/'prior.json')
    stop.rename(out/stop.name)
    start_control()
    doC()
    doD()
if __name__=='__main__':
    try:recover()
    except BaseException:
        if not (Q/'finish.json').exists():stop.touch()
        raise
