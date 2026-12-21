from wide_flow import *
import copy
def launch(ph,plans,timeout,k=1,extra=()):
    assert not stop.exists() and read(status)['holders_ok'] and read(status)['cleanup_verified']
    assert not any(not (Q/(p.name+'.done')).exists() for p in Q.glob('dispatch.*.json'))
    sp=oldspec('B3')
    assert 1<=len({t['gpu'] for t in plans})==len(plans)<=4
    assert all(0<=t['gpu']<=3 for t in plans)
    if len(plans)==4:sp['jobs'].append(copy.deepcopy(sp['jobs'][0]))
    sp.update(allowed_gpu_indices=[0,1,2,3],max_parallel=len(plans),lease_timeout_seconds=timeout+150,jobs=sp['jobs'][:len(plans)])
    name=f'{ph}-{k}'
    tasks={}
    files={W/f for f in ['wide_dispatch.py','wide_flow.py','wide_guard.py','wide_route.py','driver.py','prepare8.py','grammar8.py','render8.py','common4.py','allocation5.py','telemetry.py','witness.py','LOCK8.md','manifest.json','AUTHORIZATION.md','score4.py','analyze8.py','parse.py']}|set(extra)
    for j,t in zip(sp['jobs'],plans,strict=True):
        gpu=t['gpu']
        job=f'acl8_{ph}_{k}_{gpu}'
        which=t['base']; nine=which=='q'
        script=W/t.get('worker','worker4.py' if which=='s' else 'other.py')
        files.add(script)
        j.update(name=job,gpu_index=gpu,timeout_seconds=timeout,argv=[str(PY9 if nine else PY),'-Bu',str(script),name,job])
        j['env']=dict(oldspec('B9' if nine else 'B3')['jobs'][0]['env'])
        if nine:j['env'].update(PYTHONPATH=str(Q/'peft9'),LD_PRELOAD=sys.base_prefix+'/lib/libstdc++.so.6')
        j['env'].update(PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True',PYTHONDONTWRITEBYTECODE='1')
        tasks[job]=t
        if t['inference']:files.add(data_path(which)/t['inference'])
        if t['n']:files.update([Q/t.get('data',str(t['seed'])+'.train'),Q/t.get('plan',str(t['seed'])+'.plans')])
        if t.get('fork'):files.update(ROOT/t['fork']/k for k in ('state.pt','manifest.json','adapter_model.safetensors'))
        if t.get('adapter'):files.update([ROOT/t['adapter']/'adapter_model.safetensors', ROOT/t['adapter']/'adapter_config.json'])
    p=Q/f'{name}.spec'
    z=dict(name=ph,attempt=k,tasks=tasks,req=sum(x['r'] for x in tasks.values()),train=sum(x['n'] for x in tasks.values()),time=now())
    delay=timeout+450
    assert allow(totals(),z['req'],z['train'],len(plans)*delay/3600,delay,deadline,False,ph)
    put(p,sp,True);files.add(p)
    z.update(hashes={os.path.relpath(f,W):digest(f) for f in files})
    put(Q/f'dispatch.{name}.json',z,True)
    log('queued',ph,z['req'],z['train'])
def plan(gpu,seed,c,n,inp,base='s',adapter=None,**kw):
    return dict(gpu=gpu,seed=seed,c=c,n=n,inference=inp,adapter=adapter,base=base,r=len(read(data_path(base)/inp)) if inp else 0,**kw)
