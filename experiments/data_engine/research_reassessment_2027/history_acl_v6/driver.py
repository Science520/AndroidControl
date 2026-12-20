"""One client, one registered controller. Do not access a GPU while AndroidWorld owns the queue."""
from wide_route import *
old=W.parent/'history_acl_v5/private'
aw=W.parent/'history_acl_v5_closedloop/private'
def sources():
    table={}
    for f in sorted(old.glob('sfit*-1/launch.json')):
        assert read(f.parent/'audit.json')['success']
        for j,t in read(f)['tasks'].items():
            p=f.parent/j
            assert read(p/'checked.json')['adapter']==digest(p/'3999/adapter_model.safetensors')
            table[t['seed'],t['c']]=p.relative_to(ROOT)
    assert len(table)==20
    return table
def seal():
    files=[W/k for k in ['LOCK.md','panel.json','start.sh','offline5.sh','wide_dispatch.py','wide_guard.py','wide_flow.py','wide_route.py','driver.py','witness.py','telemetry.py','allocation5.py','common4.py','worker4.py','parse.py','score4.py','analyze.py','prepare.py','panel.py','cache4.py']]
    files.extend(Q/k for k in ('training','transfer','event','replica','R.index','R.cases','R.gold'))
    files.extend(Q/f'{s}.plans' for s in range(5101,5106))
    for (s,c),p in sources().items():
        files.extend(ROOT/p/'3999'/k for k in ['adapter_config.json','adapter_model.safetensors'])
        if s<=5105 and c=='fixed':
            files.extend(ROOT/p/'1500'/k for k in ['manifest.json','state.pt','adapter_model.safetensors'])
            files.append(old/f'{s}.plans')
    files.extend([MAN,old/'status.json',B4/'N.gold',B4/'N.cases',V.parent/'history_format_v2/private/C.gold'])
    return {os.path.relpath(f,W):digest(f) for f in files}
def batches():
    table=sources()
    for suite,timeout in [('event',3600),('transfer',11500),('replica',2900)]:
        if suite=='transfer':
            units=[(s,c) for s in range(5101,5106) for c in ('complete','match','mismatch')]
        else:units=sorted(table)
        n=len(read(Q/suite))
        assert n==dict(event=3972,transfer=12964,replica=2770)[suite]
        for j in range(0,len(units),4):
            plans=[]
            for gpu,(s,c) in enumerate(units[j:j+4]):
                train=suite=='transfer'
                t=dict(gpu=gpu,seed=s,c=c,n=6000 if train else 0,inference=str(Q/suite),base='s',r=n,adapter=None if train else str(table[s,c]/'3999'))
                if train:t['fork']=str(table[s,'fixed']/'1500')
                plans.append(t)
            yield suite+str(j//4),plans,timeout
def check_all():
    assert __debug__ and Path.cwd()==ROOT and allocation()==read(V/'private/allocation.json')
    z=read(old/'status.json')
    assert z['state']=='DONE' and z['cleanup_verified'] and z['active_leases']==0 and int((old/'wide.exit').read_text())==0
    assert z['charged_sequences']==373360 and z['training_exposures']==496208 and z['gpu_hours']<103.05
    plans=[p for _,ps,_ in batches() for p in ps]
    assert len(plans)==55 and sum(p['r'] for p in plans)==329300 and sum(p['n'] for p in plans)==90000
    assert allow({},329300,90000,83.45,11500,deadline,False)
    assert not any(allow({},r,t,h,100,deadline,False) for r,t,h in [(525601,0,0),(0,103793,0),(0,0,83.46)])
    log('checked',len(plans),'jobs',deadline)
def session(k):
    return subprocess.run(['tmux','has-session','-t','='+k],stderr=subprocess.DEVNULL).returncode==0
def client():
    owner=lock(Q/'driver.lock')
    assert not status.exists() and not (Q/'finish.json').exists()
    check_all()
    assert read(W/'manifest.json')['hashes']==seal()
    log('awaiting AndroidWorld completion and registered holder restoration')
    while not (aw/'dual.exit').exists() or session('ac-aw-dual'):
        assert not stop.exists() and time.time()<deadline-21600
        time.sleep(12)
    assert int((aw/'dual.exit').read_text())==0
    ack=read(aw/'holder-after-5102.json')
    assert all(ack[k] for k in ('watch_uuid_match','one_context_per_gpu','no_remaining_leases','supervisor_unchanged','all_workers_supervised')) and not ack['foreign']
    su=read(aw/'live-5102/summary.json')
    assert su['gpu_hours']<=3.5 and su['decodes']<=192
    assert not read(MAN.parent/'private/allocations.json') and not stop.exists()
    assert read(W/'manifest.json')['hashes']==seal()
    log('clean handoff',su)
    subprocess.run(['bash',W/'start.sh'],check=True)
    for i in range(100):
        time.sleep(3)
        assert session(SESSION4)
        if status.exists() and read(status)['cleanup_verified'] and read(status)['holders_ok']:break
    else:raise RuntimeError('entry checks failed')
    names=[]
    for ph,ps,timeout in batches():
        assert not stop.exists()
        for t in ps:
            files=[Q/Path(t['inference']).name]
            if t['n']:files.extend([Q/'training',Q/f"{t['seed']}.plans",ROOT/t['fork']/'state.pt',ROOT/t['fork']/'adapter_model.safetensors'])
            else:files.append(ROOT/t['adapter']/'adapter_model.safetensors')
            hashes=read(W/'manifest.json')['hashes']
            assert all(hashes[os.path.relpath(f,W)]==digest(f) for f in files)
        d=run(ph,ps,timeout)
        auditfit(d);names.append(d.name)
        log('verified',d.name)
    put(Q/'finish.json',dict(state='DONE'),True)
    for i in range(100):
        time.sleep(3)
        if read(status)['state']=='DONE':break
    z=read(status)
    assert z['state']=='DONE' and z['holders_ok'] and z['cleanup_verified'] and not z['active_leases']
    assert z['charged_sequences']==329300 and z['training_exposures']==90000 and z['gpu_hours']<=83.45
    (Q/'witness.stop').touch()
    report=coverage()
    assert len(report['jobs'])==55
    put(W/'restoration.json',dict(verified=55,gpu_hours=z['gpu_hours'],cards=report['cards'],max_gap=report['max_gap']))
    subprocess.run(['bash',W/'offline5.sh','parse.py',*names],check=True)
    subprocess.run([sys.executable,'-Bu',W/'analyze.py'],check=True)
    subprocess.run([sys.executable,'-Bu',W/'publish.py'],check=True)
    log('analysis and report complete')
if __name__=='__main__':
    if sys.argv[1:]==['arm']:
        check_all()
        put(W/'manifest.json',dict(utc=now(),hashes=seal()),True)
    elif sys.argv[1:]==['run']:
        try:client()
        except BaseException:
            if not (Q/'finish.json').exists():stop.touch()
            raise
    else:check_all()
