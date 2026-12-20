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

from design7 import *
from functools import lru_cache
prior=W.parent/'history_acl_v6/private'
def continuations():
    table={}
    for f in sorted(prior.glob('transfer*-1/launch.json')):
        assert read(f.parent/'audit.json')['success']
        for j,t in read(f)['tasks'].items():
            p=f.parent/j
            assert read(p/'checked.json')['adapter']==digest(p/'3000/adapter_model.safetensors')
            table[t['seed'],t['c']]=p.relative_to(ROOT)/'3000'
    assert len(table)==15
    return table
def seal():
    files=list(W.glob('*.py'))+list(W.glob('*.sh'))+[W/'LOCK.md',MAN,old/'s.scores',old.parent/'schedule.py',prior/'status.json',V/'v3.py',ARCH/'design.py']
    files.extend(Q/k for k in ('training','R.index','R.cases','R.gold',*SUITES))
    files.extend(Q/f'{s}.plans' for s in range(5106,5116))
    files.extend(old/f for _,_,f,_ in read(old/'s.scores'))
    files.extend(prior.glob('event*-1/acl6_*/scores'))
    files.extend(prior.glob('event*-1/launch.json'))
    files.extend([B4/'N.gold',B4/'N.cases',B4/'N.index',B4/'dev.index'])
    files.extend(V.parent/'history_format_v2/private'/f for f in ('C.gold','C.cases'))
    for (s,c),p in sources().items():
        files.extend(ROOT/p/'3999'/k for k in ['adapter_config.json','adapter_model.safetensors'])
        if s>=5106 and c=='fixed':
            files.extend(ROOT/p/'1500'/k for k in ['manifest.json','state.pt','adapter_model.safetensors'])
            files.append(old/f'{s}.plans')
    for p in continuations().values():
        files.extend(ROOT/p/k for k in ['adapter_config.json','adapter_model.safetensors'])
    files.extend([W/'manifest.json',W/'AMENDMENT.md',Q/'probea0-1/launch.json',Q/'probea0-1/audit.json',Q/'attempt1/budget.jsonl'])
    files.extend(Q.glob('probea0-1/acl7_*/outputs'))
    return {os.path.relpath(f,W):digest(f) for f in sorted(set(files))}
@lru_cache(None)
def size(name):
    return len(read(Q/name)) if name else 0
def batches():
    a=continuations()
    orig=sources()
    def wave(label,units,suite,timeout,bs,train=False):
        for i in range(0,len(units),4):
            tasks=[]
            ph=label+str(i//4)
            if ph=='probea0':ph='probefinish0'
            for gpu,(s,c) in enumerate(units[i:i+4]):
                adapter=None
                if not train:adapter=str(a[s,c] if suite=='extra' else orig[s,c]/'3999')
                t=dict(seed=s,c=c,gpu=gpu,n=6000*int(train),r=size(suite),base='s',batch=bs,
                       inference=str(Q/suite) if suite else None,adapter=adapter)
                if train and c!='parent':t['fork']=str(parents[s])
                if c=='parent':parents[s]=(Q/(ph+'-1')/f'acl7_{ph}_1_{gpu}/1500').relative_to(ROOT)
                if ph=='probefinish0':
                    t['prefix']='acl7_probea0_1_'+str(gpu)
                    prior_job=read(Q/'probea0-1/launch.json')['tasks'][t['prefix']]
                    assert all(prior_job[k]==t[k] for k in ['c','adapter','seed','gpu','r','inference'])
                    assert sum(1 for _ in (Q/'probea0-1'/t['prefix']/'outputs').open())==144
                    t['r']-=144
                tasks.append(t)
            yield ph,tasks,timeout
    yield from wave('probea',sorted(a),'extra',1120,12)
    yield from wave('probebridge',sorted(orig)[:2],'bridge',1650,10)
    yield from wave('probeb',sorted(orig)[2:18],'missing',900,10)
    yield from wave('probetail',sorted(orig)[18:],'missing',690,10)
    parents={s:orig[s,'fixed']/'1500' for s in range(5106,5111)}
    yield from wave('parent',[(s,'parent') for s in range(5111,5116)],None,2700,8,True)
    yield from wave('control',[(s,'complete') for s in range(5106,5116)],'baseline',5100,8,True)
    follow=[(s,c) for s in range(5106,5116) for c in ARMS[1:]]
    yield from wave('follow',follow[:16],'standard',4800,8,True)
    yield from wave('last',follow[16:],'standard',4230,8,True)
def check_all():
    assert __debug__ and Path.cwd()==ROOT and allocation()==read(V/'private/allocation.json')
    z=read(prior/'status.json')
    assert z['state']=='DONE' and z['cleanup_verified'] and z['active_leases']==0 and int((prior/'driver.exit').read_text())==0
    assert z['charged_sequences']==329300 and z['training_exposures']==90000 and z['gpu_hours']<=42.737
    before=read(old/'status.json')
    assert before['gpu_hours']<=103.05 and before['charged_sequences']==373360 and before['training_exposures']==496208
    plans=[p for _,ps,_ in batches() for p in ps]
    assert len(plans)==70 and sum(p['r'] for p in plans)==195206 and sum(p['n'] for p in plans)==210000
    assert sum(p['r'] for p in plans if not p['n'])==50206
    for ph,r,e,h in [('probe',51000,0,6),('parent',145000,210000,36)]:
        assert allow({},r,e,h,5000,deadline,False,ph)
        assert not any(allow({},r+x,e+y,h+z,5000,deadline,False,ph) for x,y,z in [(1,0,0),(0,1,0),(0,0,.01)])
    assert read(Q/'probea0-1/audit.json')['verified']
    assert totals()['probea0-1'][0]==768
    assert all(digest(W/k)==v for k,v in read(W/'manifest.json')['hashes'].items() if k.startswith(('private/','../')) or k in ['LOCK.md','design7.py','prepare.py','score4.py'])
    log('checked',len(plans),'jobs',deadline)
def session(k):
    return subprocess.run(['tmux','has-session','-t','='+k],stderr=subprocess.DEVNULL).returncode==0
def client():
    owner=lock(Q/'driver.lock')
    assert not status.exists() and not (Q/'finish.json').exists()
    check_all()
    assert read(W/'continuation.json')['hashes']==seal()
    commit=subprocess.check_output(['git','log','-1','--format=%H','--',W/'continuation.json'],text=True).strip()
    assert commit and subprocess.check_output(['git','show',commit+':'+str((W/'continuation.json').relative_to(ROOT))])==(W/'continuation.json').read_bytes()
    put(Q/'continuation.commit',commit+chr(10),True)
    assert int((aw/'dual.exit').read_text())==0 and not session('ac-aw-dual')
    ack=read(aw/'holder-after-5102.json')
    assert all(ack[k] for k in ('watch_uuid_match','one_context_per_gpu','no_remaining_leases','supervisor_unchanged','all_workers_supervised')) and not ack['foreign']
    su=read(aw/'live-5102/summary.json')
    assert su['gpu_hours']<=3.5 and su['decodes']<=192
    assert not read(MAN.parent/'private/allocations.json') and not stop.exists()
    assert read(W/'continuation.json')['hashes']==seal()
    log('clean handoff',su)
    subprocess.run(['bash',W/'start.sh'],check=True)
    for i in range(100):
        time.sleep(3)
        assert session(SESSION4)
        if status.exists() and read(status)['cleanup_verified'] and read(status)['holders_ok']:break
    else:raise RuntimeError('entry checks failed')
    names=[]
    assert list(Q.glob('*-1/launch.json'))==[Q/'probea0-1/launch.json']
    for ph,ps,timeout in batches():
        assert not stop.exists()
        for t in ps:
            files=[Path(t['inference'])] if t['r'] else []
            if t['n']:files.extend([Q/'training',Q/f"{t['seed']}.plans"])
            else:files.extend(ROOT/t['adapter']/f for f in ['adapter_model.safetensors','adapter_config.json'])
            if t.get('fork'):
                cp=ROOT/t['fork']
                if t['seed']>=5111:
                    assert read(cp.parent/'checked.json')['manifest']==digest(cp/'manifest.json')
                    assert all(digest(cp/f)==h for f,h in read(cp/'manifest.json').items())
                else:files.extend(cp/f for f in ['state.pt','adapter_model.safetensors','manifest.json'])
            hashes=read(W/'continuation.json')['hashes']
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
    assert z['charged_sequences']==195974 and z['training_exposures']==210000 and z['gpu_hours']<=42
    assert read(W/'continuation.json')['hashes']==seal()
    (Q/'witness.stop').touch()
    report=coverage()
    assert len(report['jobs'])==74
    put(W/'restoration.json',dict(interrupted=4,verified=74,gpu_hours=z['gpu_hours'],cards=report['cards'],max_gap=report['max_gap']))
    subprocess.run(['bash',W/'offline5.sh','parse.py',*names],check=True)
    subprocess.run(['bash',W/'offline5.sh','rescore.py'],check=True)
    subprocess.run([sys.executable,'-Bu',W/'analyze.py'],check=True)
    subprocess.run([sys.executable,'-Bu',W/'publish.py'],check=True)
    log('analysis and report complete')
if __name__=='__main__':
    if sys.argv[1:]==['arm']:
        check_all()
        put(W/'continuation.json',dict(utc=now(),hashes=seal()),True)
    elif sys.argv[1:]==['run']:
        try:client()
        except BaseException:
            if not (Q/'finish.json').exists():stop.touch()
            raise
    else:check_all()
