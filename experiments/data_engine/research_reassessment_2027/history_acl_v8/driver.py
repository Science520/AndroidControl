"""Detached prospective client. The selective controller retains all GPU authority."""
from wide_route import *
from sources8 import *
import csv
def waves():
    cp,models,_=inventory()
    seeds=range(5106,5116)
    for label,units,suite,timeout in [
        ('bbase',[(s,'complete') for s in seeds],'BL',2000),
        ('btest',[(s,a)for s in seeds for a in ('mixed','type')],'B',830),
        ('cfit',[(s,a) for s in seeds for a in ('insertion','both','sham')],'C',4550),
        ('cref',[(s,a)for s in seeds for a in ('complete','deletion')],'C',1900)]:
        for i in range(0,len(units),4):
            tasks=[];name=label+str(i//4)
            for gpu,(s,c) in enumerate(units[i:i+4]):
                train=label=='cfit'
                x=dict(seed=s,c=c,gpu=gpu,n=6000 if train else 0,base='s',r={'BL':3596,'B':1380,'C':3351}[suite],inference=str(Q/suite))
                if train:x.update(fork=str(cp[s].relative_to(ROOT)))
                else:x.update(adapter=str(models[s,'mixed' if c=='deletion' else c].relative_to(ROOT)))
                tasks.append(x)
            yield name,tasks,timeout
def review(stage):
    subprocess.run(['tmux','new-session','-d','-s','ac-acl-v8-codex-'+stage,'-c',str(W),
                    'umask 077; export PATH='+os.environ['PATH']+'; exec bash remote_review.sh '+stage],check=True)
def check():
    assert __debug__ and Path.cwd()==ROOT and allocation()==read(V/'private/allocation.json')
    assert int((J/'private/driver.exit').read_text())==0 and read(J/'restoration.json')['verified']==74
    assert int((Q/'tests.exit').read_text())==0
    for group,n,r,e in [('b',30,63560,0),('c',50,167550,180000)]:
        tasks=[x for ph,ts,_ in waves() if ph.startswith(group) for x in ts]
        assert (len(tasks),sum(x['r'] for x in tasks),sum(x['n'] for x in tasks))==(n,r,e)
    for ph,(r,e,h) in LIMITS.items():
        assert allow({},r,e,h,5000,deadline,False,ph)
        assert all(not allow({},r+a,e+b,h+c,5000,deadline,False,ph) for a,b,c in [(1,0,0),(0,1,0),(0,0,.01)])
    log('specifications checked',80)
def commit(filename):
    f=W/filename
    sha0=subprocess.check_output(['git','log','-1','--format=%H','--',f],text=True).strip()
    assert sha0 and subprocess.check_output(['git','show',sha0+':'+str(f.relative_to(ROOT))])==f.read_bytes()
    put(Q/(filename+'.commit'),sha0+'\n',True)
def settle(label):
    ts=[v for k,v in totals().items() if k[0]==label]
    assert all(y[3] for y in ts)
    cost=[sum(v[i] for v in ts) for i in range(3)]
    assert all(x<=y for x,y in zip(cost,LIMITS[label]))
    log('settled',label,cost)
    put(Q/(label+'.settled'),cost,True)
def start_control():
    assert not read(MAN.parent/'private/allocations.json') and not stop.exists()
    subprocess.run(['bash',W/'start.sh'],check=True)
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
    put(W/'restoration8.json',dict(verified=len(report['jobs']),gpu_hours=z['gpu_hours'],cards=report['cards'],max_gap=report['max_gap']))
def main():
    owner=lock(Q/'driver.lock')
    check();commit('manifest.json');commit('AUTHORIZATION.md')
    assert not status.exists() and not list(Q.glob('*-1/launch.json'))
    frozen=read(W/'manifest.json')['hashes']
    assert frozen==inputs8()
    assert sum(r['pass_check']!='True' for r in csv.DictReader((J/'capability.csv').open()))<=3
    start_control()
    _,_,init=inventory()
    for label,n in [('b',63560),('c',167550)]:
        assert frozen==inputs8()
        names=[]
        for ph,ts,timeout in waves():
            if ph[0]!=label:continue
            for u in ts:
                files=[Path(u['inference'])]
                if u['n']:files+=[Q/f"{u['seed']}.train",Q/f"{u['seed']}.plans",ROOT/u['fork']/'state.pt',ROOT/u['fork']/'adapter_model.safetensors']
                else:files+=[ROOT/u['adapter']/k for k in ['adapter_config.json','adapter_model.safetensors']]
                assert all(digest(f)==frozen[os.path.relpath(f,W)] for f in files)
            d=run(ph,ts,timeout);auditfit(d)
            for j,t in read(d/'launch.json')['tasks'].items():
                if t['n']:assert read(d/j/'fit.json')['init']==init[t['seed']]
            names.append(d.name);log('audited',d.name)
        settle(label)
        assert frozen==inputs8()
        subprocess.run(['bash',W/'offline5.sh','parse.py',*names],check=True)
        subprocess.run(['bash',W/'offline5.sh','independent8.py',str(n),*names],check=True)
        subprocess.run([sys.executable,'-Bu',W/'analyze8.py',label.upper(),*names],check=True)
        review(label.upper())
        if label=='b':assert (W/'STAGE_B.md').stat().st_size>100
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
if __name__=='__main__':
    if sys.argv[1:]==['arm']:
        check()
        put(W/'manifest.json',dict(utc=now(),hashes=inputs8()),True)
    elif sys.argv[1:]==['run']:
        try:main()
        except BaseException:
            if not (Q/'finish.json').exists():stop.touch()
            raise
    else:check()
