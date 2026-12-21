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
        data=read(Q/t.get('data',str(t['seed'])+'.train'))
        s=t['seed'];plan0=read(Q/t.get('plan',f'{s}.plans'))[t['c']]
        if t['c']=='tech':
            plan0=sorted(plan0,key=lambda u:-sum(map(len,data[u[0]]['entries'][u[1]])))[:16]+sorted(plan0,key=lambda u:-math.prod(data[u[0]]['grid']))[:16]
        assert len(plan0)==t['n']==info['exposures']==4*info['steps']
        for r,((i,k),v) in enumerate(zip(plan0,records(p/'exposures'),strict=True)):
            z=data[i];a,b=z['entries'][k]
            assert v==[r//4+1,i,k,sha(dump(a)),sha(dump(b)),z['pixels'],len(a),len(b)]
        cp=p/str(t.get('offset',1500)+info['steps'])
        assert all(digest(cp/f)==h for f,h in read(cp/'manifest.json').items())
        if t['r']:assert sum(1 for _ in records(p/'outputs'))==t['r']
        put(p/'checked.json',dict(exposures=digest(p/'exposures'),fit=info,adapter=digest(cp/'adapter_model.safetensors'),outputs=digest(p/'outputs') if t['r'] else None,manifest=digest(cp/'manifest.json')),True)
        log('verified exposure and checkpoint',job,info['steps'],info['peak'],info['seconds'])
