from wide_dispatch import *
import csv
def check():
    a=read(status)
    assert not stop.exists() and a['state'] not in ['BLOCKED','STOPPED','RECOVERY_REQUIRED','DONE'] and time.time()<deadline-21600
    assert time.time()-a['heartbeat_unix']<25
def run(ph,ps,timeout,extra=(),attempt=1):
    check()
    name=ph+'-'+str(attempt)
    f=Q/f'dispatch.{name}.json'
    if not f.exists():launch(ph,ps,timeout,k=attempt,extra=extra)
    else:assert list(read(f)['tasks'].values())==sorted(ps,key=lambda t:t['gpu'])
    while not (Q/(f.name+'.done')).exists():
        check();time.sleep(4)
    check()
    d=Q/name
    assert read(d/'audit.json')['success'] and read(d/'audit.json')['verified'] and check_health()==(True,0)
    return d
def auditfit(d):
    for job,t in read(d/'launch.json')['tasks'].items():
        if not t['n']:
            assert t['base']=='s' and sum(1 for _ in records(d/job/'outputs'))==t['r']
            continue
        p=d/job
        info=read(p/'fit.json')
        data=read(data_path(t['base'])/'training')
        s=t['seed'];plan0=read(Q/f'{s}.plans')[t['c']]
        if t['c']=='tech':
            plan0=sorted(plan0,key=lambda u:-sum(map(len,data[u[0]]['entries'][u[1]])))[:16]+sorted(plan0,key=lambda u:-math.prod(data[u[0]]['grid']))[:16]
        assert len(plan0)==t['n']==info['exposures']==4*info['steps']
        for r,((i,k),v) in enumerate(zip(plan0,records(p/'exposures'),strict=True)):
            z=data[i];a,b=z['entries'][k]
            assert v==[r//4+1,i,k,sha(dump(a)),sha(dump(b)),z['pixels'],len(a),len(b)]
        cp=p/str(info['steps'])
        assert all(digest(cp/f)==h for f,h in read(cp/'manifest.json').items())
        assert sum(1 for _ in records(p/'outputs'))==t['r']
        put(p/'checked.json',dict(exposures=digest(p/'exposures'),fit=info,adapter=digest(cp/'adapter_model.safetensors'),outputs=digest(p/'outputs')),True)
        log('verified exposure and checkpoint',job,info['steps'],info['peak'],info['seconds'])
def gates(d,which):
    env=cpu_env(which=='q')
    if which=='q':env['PYTHONPATH']=str(Q/'peft9')
    subprocess.run([PY9 if which=='q' else PY,'-Bu',W/'checkgate.py',d.name,which],cwd=ROOT,env=env,check=True)
    v=[x for p in d.glob('acl5_*') if read(d/'launch.json')['tasks'][p.name]['base']==which for x in read(W/(p.name+'.gate.json'))]
    return all(x['ok'] for x in v),all(x['v']>=.95*x['n'] for x in v)
def devfit(which,stress='stress'):
    d=run(stress,[plan(0,501,'tech',32,'speed',which)],1200)
    auditfit(d)
    for s,n,label in [(501,3200,'pilot'),(502,3400,'cal')]:
        d=run(which+label,[plan(0,s,'dev',n,'gate',which)],5200 if which=='s' else 11200)
        auditfit(d)
        good,valid=gates(d,which)
        log(which,label,good,valid)
        if good or not valid:break
    put(Q/f'{which}.eligible',dict(passed=good,valid=valid,last=d.name),True)
if __name__=='__main__':devfit(sys.argv[1],sys.argv[2])
