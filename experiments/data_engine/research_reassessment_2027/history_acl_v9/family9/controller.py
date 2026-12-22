"""Stage 3 client of the unchanged selective manager. No concurrent client dispatch."""
from score_family import *
from backend import MODELS
from live_guard import check_health,pre,restored
from live_flow import LIMITS,deadline,stop,status,append
from allocation5 import allocation
import copy,itertools,hashlib,traceback
HERE=W/'family9'
ORDER='sget'
FROZEN=HERE/'inputs.json'
STATE=DIR/'state.json'
BUDGET=DIR/'charges.jsonl'

def pin():
    files=[W/'AUTHORIZATION.md',W/'manifest9.json',W/'assets9.json',W/'LOCK9.md',HERE/'LOCK.md']
    files.extend(HERE.glob('*.py'))
    files.extend(HERE.glob('*.sh'))
    files.extend(DIR/k for k in ['train','dev','rep','pilot.plan'])
    files.extend(DIR/f'{s}.plan' for s in range(5116,5122))
    files.extend([Q/'Q2.gold',Q/'Q2.cases',V.parent/'history_format_v2/private/C.gold'])
    for d in MODELS.values():
        files.extend(p for p in d.iterdir() if p.suffix in ('.json','.safetensors','.txt','.jinja'))
    files.extend((Q/'wheels').glob('*.whl'))
    return {os.path.relpath(f,W):digest(f) for f in sorted(set(files))}
def charge():
    cost={k:[0,0,0.] for k in ORDER}
    if not BUDGET.exists():return cost
    batches={}
    for line in BUDGET.read_text().splitlines():
        row=json.loads(line)
        if 'reserve' in row:
            assert row['phase'] not in batches
            batches[row['phase']]=row
        else:
            b=batches[row['phase']]
            assert 'actual' not in b
            b['actual']=row['actual']
    for b in batches.values():
        for t in b['tasks']:
            r=cost[t['model']]
            r[0]+=t['r'];r[1]+=t['n'];r[2]+=b.get('actual',b['reserve'])
    return cost
def can(tasks,timeout):
    cost=charge()
    for t in tasks:
        k=t['model']
        v=cost[k]
        v[0]+=t['r'];v[1]+=t['n'];v[2]+=(timeout+450)/3600
        if any(a>b for a,b in zip(v,LIMITS[k])):return False
    return time.time()+timeout+450<deadline
def task(k,c,seed,lr,cp=None):
    return dict(model=k,arm=c,seed=seed,lr=lr,fork=str(cp.relative_to(Q)) if cp else None,
                n=3200 if c=='pilot' else 6000,r=1600 if c=='pilot' else 0 if c=='parent' else 3200)
def wave(ph,tasks,timeout):
    assert not stop.exists() and can(tasks,timeout) and 1<=len(tasks)<=4
    assert check_health()==(True,0) and allocation()==read(V/'private/allocation.json')
    name=ph+'-1'
    d=Q/name
    d.mkdir()
    sp=oldspec('B3')
    sp['jobs']=[copy.deepcopy(sp['jobs'][0]) for _ in tasks]
    sp.update(max_parallel=len(tasks),allowed_gpu_indices=[0,1,2,3],lease_timeout_seconds=timeout+150)
    jobs={}
    files={HERE/'job.py',HERE/'backend.py',HERE/'records9.py',HERE/'score_family.py',FROZEN,
           W/'common4.py',W/'render9.py',W/'geometry9.py',DIR/'train',DIR/'dev',DIR/'rep'}
    for i,(t,j) in enumerate(zip(tasks,sp['jobs'],strict=True)):
        job=f'acl9_{ph}_1_{i}'
        nine=t['model'] in 'ge'
        env=dict(oldspec('B9' if nine else 'B3')['jobs'][0]['env'])
        env.update(PYTHONDONTWRITEBYTECODE='1',PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True')
        if nine:env.update(LD_PRELOAD=sys.base_prefix+'/lib/libstdc++.so.6')
        j.update(gpu_index=i,name=job,timeout_seconds=timeout,env=env,
                 argv=[str(PY9 if nine else PY),'-Bu',str(HERE/'job.py'),name,job])
        jobs[job]=t
        files.add(DIR/('pilot.plan' if t['arm']=='pilot' else str(t['seed'])+'.plan'))
        if t['fork']:files.add(Q/t['fork']/'digest.json')
    spec=Q/(name+'.spec')
    put(spec,sp,True)
    files.add(spec)
    manifest=read(FROZEN)
    hashes={os.path.relpath(p,W):digest(p) for p in files}
    assert all(v==manifest.get(k,v) for k,v in hashes.items())
    assert all(j['memory_gib']==40 for j in sp['jobs'])
    pre(d,'before')
    assert not stop.exists() and can(tasks,timeout)
    rel=Path('experiments/gui_factory/leases')/('acl9-'+name+'-'+uuid.uuid4().hex[:10])
    put(d/'wrapper.log','v5 lease '+str(rel)+'\n',True)
    put(d/'lease',str(rel)+'\n',True)
    put(d/'launch.json',dict(name=ph,phase=ph,attempt=1,tasks=jobs,hashes=hashes),True)
    append(BUDGET,dict(phase=ph,reserve=(timeout+450)/3600,tasks=tasks))
    put(STATE,dict(phase=ph,state='RUNNING',devices=len(tasks),utc=now()))
    log('starting',ph,len(tasks))
    tick=time.monotonic()
    try:
        with (d/'controller.log').open('xb') as stream:
            rc=subprocess.run([REVIEW,'-Bu',MAN,'run','--directory',rel,spec],env=maskenv(False),stdout=stream,stderr=subprocess.STDOUT).returncode
        put(d/'v5.exit',rc,True)
    finally:
        ok=restored(d)
    append(BUDGET,dict(phase=ph,actual=(time.monotonic()-tick)/3600))
    assert ok and check_health()==(True,0) and all(all(a<=b for a,b in zip(v,LIMITS[k]))for k,v in charge().items())
    put(STATE,dict(phase=ph,state='VERIFIED',cost=charge(),utc=now()))
    return [(t,d/job,scores(d/job,t))for job,t in jobs.items()]
def pilots():
    todo=list(ORDER)
    selected={}
    for attempt in range(2):
        if not todo:break
        lr=2e-4 if attempt==0 else 1e-4
        tests=[task(k,'pilot',5124,lr)for k in todo]
        done=wave(f'fp{attempt}',tests,5700)
        todo=[]
        for t,p,z in done:
            k=t['model']
            fit=read(p/'fit.json')
            gate0=gate(z)
            f=fit['train_s']/3200
            g=fit['gen_s']/1600
            expected=(216000*f+96000*g)/3600
            room=LIMITS[k][2]-charge()[k][2]
            status0='stop'
            if gate0['field']=='informative':
                if expected<=room:
                    selected[k]=dict(lr=lr,ability=gate0['agreement'],train_s=f,reply_s=g)
                    status0='admitted'
                else:status0='projected_over_cap'
            elif not attempt and gate0['field']=='invalid':
                todo.append(k)
                status0='calibration'
            elif gate0['field']=='uninformative':status0='uninformative'
            put(W/f'gate9_{k}_{attempt}.json',dict(model=k,pilot=attempt,lr=lr,development=gate0,decision=status0,
                projected_h=expected,available_h=room,train_s=f,reply_s=g),True)
            log('pilot settled',k,status0)
    return selected
def replication(k,x):
    parents={};folders=[]
    grid=[(c,seed) for c in ['parent',*ARMS] for seed in range(5116,5122)]
    for i in range(0,len(grid),4):
        batch=[task(k,c,s,x['lr'],parents.get(s)) for c,s in grid[i:i+4]]
        assert all(t['arm']=='parent' or t['fork'] for t in batch)
        expected=6000*x['train_s']+max(t['r'] for t in batch)*x['reply_s']
        timeout=int(expected*1.45+240)
        if not can(batch,timeout):return 'budget_stop'
        for t,p,z in wave(f'fr{k}{i:02d}',batch,timeout):
            if t['arm']=='parent':parents[t['seed']]=p/'adapter'
            else:folders.append(p)
    assert len(folders)==30
    return 'replicated' if report(k,folders,x['ability']) else 'criteria_unmet'
def wait_main():
    while time.time()<deadline:
        if stop.exists():raise RuntimeError('primary queue stopped')
        if status.exists():
            a=read(status)
            if a['state'] in ('BLOCKED','STOPPED','RECOVERY_REQUIRED'):raise RuntimeError('primary gate failed')
            if a['state']=='DONE' and a['cleanup_verified'] and (Q/'client.exit').exists():
                assert int((Q/'client.exit').read_text())==0 and (W/'decision9.json').exists()
                return
            if time.time()-a['heartbeat_unix']>300:raise RuntimeError('primary heartbeat expired')
        time.sleep(30)
    raise TimeoutError
def execute():
    assert not BUDGET.exists() and not STATE.exists()
    assert subprocess.check_output(['git','show','HEAD:'+str(FROZEN.relative_to(ROOT))],cwd=ROOT)==FROZEN.read_bytes()
    log('waiting for Qwen completion')
    wait_main()
    assert pin()==read(FROZEN)
    assert allocation()==read(V/'private/allocation.json')
    assert check_health()==(True,0)
    lockfd=lock(Q/'owner.lock')
    assert not stop.exists()
    selected=pilots()
    verdict={}
    for k in ORDER:
        verdict[k]=replication(k,selected[k]) if k in selected else 'not_admitted'
    pre(DIR,'terminal')
    put(W/'families9.json',dict(utc=now(),result=verdict,cost=charge()),True)
    put(STATE,dict(state='DONE',utc=now(),cleanup_verified=True))
if __name__=='__main__':
    if sys.argv[1]=='freeze':put(FROZEN,pin(),True)
    if sys.argv[1]=='run':
        try:execute()
        except BaseException:
            put(STATE,dict(state='STOPPED_CHECK_LOG',utc=now()))
            raise
