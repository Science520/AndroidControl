from flow4 import *
def launch(ph,plans,timeout,k=1,extra=()):
    assert not stop.exists() and read(status)['holders_ok'] and read(status)['cleanup_verified']
    assert not any(not (Q/(p.name+'.done')).exists() for p in Q.glob('dispatch.*.json'))
    sp=oldspec('B3')
    sp.update(allowed_gpu_indices=[0,1,2],max_parallel=len(plans),lease_timeout_seconds=timeout+150,jobs=sp['jobs'][:len(plans)])
    name=f'{ph}-{k}'
    tasks={}
    files=set([W/f for f in ('common4.py','flow4.py','guard4.py','worker4.py','dispatch4.py','telemetry.py','witness.py','IDEAS.md','PRIOR_ART.csv','plan4.py','tests.json')]+[Q/'base.ok']+list(extra))
    for j,(gpu,s,c,n,inp,adapter) in zip(sp['jobs'],plans,strict=True):
        job=f'acl4_{ph}_{k}_{gpu}'
        j.update(name=job,gpu_index=gpu,timeout_seconds=timeout,argv=[str(PY),'-Bu',str(W/'worker4.py'),name,job])
        j['env'].update(PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True',PYTHONDONTWRITEBYTECODE='1')
        tasks[job]=dict(seed=s,c=c,n=n,inference=inp,adapter=adapter,r=len(read(Q/inp)) if inp else 0)
        if inp:files.add(Q/inp)
        if n:files.update([Q/'training',Q/f'{s}.plans'])
    p=Q/f'{name}.spec';put(p,sp,True);files.add(p)
    z=dict(name=ph,attempt=k,tasks=tasks,req=sum(x['r'] for x in tasks.values()),train=sum(x['n'] for x in tasks.values()),hashes={str(f.relative_to(W)):digest(f) for f in files},time=now())
    put(Q/f'dispatch.{name}.json',z,True)
    log('queued',ph,z['req'],z['train'])
if __name__=='__main__':
    if sys.argv[1]=='speed':launch('speed',[(0,413,50,32,'speed',None)],600)
    if sys.argv[1]=='pilot':
        assert read(Q/'speed-1/audit.json')['success']
        launch('pilot',[(0,413,50,3200,'gate',None)],4200)
