"""Continue after a verified end of B and the owner's prospective change."""
from driver import *
import shutil
def inputsQ():
    files=[W/k for k in 'manifest.json PANEL_CHANGE.md AMENDMENT8.md PANEL_Q_AMENDMENT.md Q_episodes.sha256 Q_inventory.json selectQ.py cacheQ.py prepareQ.py workerQ.py batchesQ.py parseQ.py independentQ.py analyzeQ.py sectionsQ.py driverQ.py testsQ.py resume8.sh panel_handoff.sh'.split()]
    files.extend(Q/k for k in ('Q.cases','Q.gold','Q.groups','Q.index','Cprimary','Cdual'))
    frozen=read(W/'manifest.json')['hashes']
    assert inputs8()==frozen
    assert int((Q/'testQ.exit').read_text())==0
    return {os.path.relpath(f,W):digest(f) for f in files}
def queue():
    for ph,ts,timeout in waves():
        if not ph.startswith('c'):continue
        for u in ts:
            dual=bool(u['n'])
            u.update(worker='workerQ.py',inference=str(Q/('Cdual' if dual else 'Cprimary')),r=3951 if dual else 3397)
        yield ph,ts,timeout
def boundary():
    assert (Q/'b.settled').exists() and (W/'STAGE_B.md').stat().st_size>100
    assert (W/'B_decision.json').is_file() and (Q/'review/B.log').exists()
    assert stop.exists() and read(status)['state']=='STOPPED' and read(status)['cleanup_verified']
    assert 'Stage B settled' in (Q/'panel-handoff.log').read_text()
    assert 'AssertionError' in (Q/'driver.log').read_text().splitlines()[-1]
    assert all(k.startswith('b') and v[3] for k,v in totals().items())
    assert sum(v[0] for v in totals().values())==63560
    assert check_health()==(True,0)
    assert not list(Q.glob('dispatch.c*.json'))
    out=Q/'boundary';out.mkdir()
    for f in [*Q.glob('wide_entry.*'),*Q.glob('stop.*'),Q/'budget.jsonl',Q/'driver.log',Q/'flow.log']:
        shutil.copy2(f,out/f.name)
    for f in [status,Q/'driver.exit',W/'PARTIAL.md',stop]:f.rename(out/f.name)
    log('verified B boundary')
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
    subprocess.run([sys.executable,'-Bu',W/'driverD.py'],check=True)
    settle('d')
    close_control()
    review('D')
    log('all stages closed')
def mainQ():
    owner=lock(Q/'driver.lock')
    commit('manifestQ.json')
    assert inputsQ()==read(W/'manifestQ.json')['hashes']
    boundary()
    start_control()
    doC()
    doD()
if __name__=='__main__':
    if sys.argv[1:]==['arm']:
        tasks=[u for _,ts,_ in queue() for u in ts]
        assert (len(tasks),sum(v['r'] for v in tasks),sum(v['n'] for v in tasks))==(50,186470,180000)
        assert not list(Q.glob('dispatch.c*.json'))
        put(W/'manifestQ.json',dict(utc=now(),hashes=inputsQ()),True)
        log('C amendment ready')
    elif sys.argv[1:]==['run']:
        try:mainQ()
        except BaseException:
            if not (Q/'finish.json').exists():stop.touch()
            raise
    else:raise ValueError()
