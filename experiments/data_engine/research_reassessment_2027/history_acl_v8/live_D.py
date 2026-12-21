"""Gate the non-Qwen check on development data only. Never decode Q."""
from driver import *
from live_route import run
from verifyD import verify
H=Q/'smol_cache'
SEEDS=range(5106,5111)
def lockD():
    names='checkD.py manifestQ.json manifest.json LOCK_D.md prepareD.py smol8.py verifyD.py fetch8.py driverD.py workerD.py parseD.py independentD.py analyze8.py render8.py score4.py'.split()
    files=[W/k for k in names]
    files+=[H/'gate',H/'rep',B4/'413.plans',B4/'414.plans',Q/'R.groups',Q/'R.cases',Q/'R.gold',V.parent/'history_format_v2/private/C.gold',V.parent/'history_format_v2/private/C.cases']
    files+=[H/(str(s)+'.'+k)for s in [413,414,*SEEDS] for k in ['plans','train']]
    files+=list((Q/'ddeps').rglob('*.py'))
    return dict(weights=verify(),hashes={os.path.relpath(f,W):digest(f)for f in files})
def auditD():
    m=read(W/'manifestD.json')
    assert m['inputs']==lockD()
    for k,h in read(W/'manifest.json')['hashes'].items():assert digest(W/k)==h,k
def task(s,c,gpu=0,parent=None):
    n=3200 if s==413 else 3400 if s==414 else 6000
    f=H/'gate' if c=='pilot' else None if c=='parent' else H/'rep'
    t=dict(gpu=gpu,seed=s,c=c,base='s',worker='workerD.py',data=f'smol_cache/{s}.train',plan=f'smol_cache/{s}.plans',n=n,offset=1500 if parent else 0,inference=str(f)if f else None,r=1200 if c=='pilot' else 3351 if parent else 0)
    if parent:t.update(fork=str((parent/'1500').relative_to(ROOT)))
    return t
def runD(ph,tasks,timeout):
    d=run(ph,tasks,timeout,extra=[W/k for k in ['manifestD.json','LOCK_D.md','driverD.py','smol8.py','parseD.py','independentD.py']])
    auditfit(d)
    return d
def scores(names,n):
    subprocess.run(['bash',W/'offline5.sh','parseD.py',*names],check=True)
    subprocess.run(['bash',W/'offline5.sh','independentD.py',str(n),*names],check=True)
def pilot(s):
    d=runD('dpilot'+str(s),[task(s,'pilot')],4100)
    scores([d.name],1200)
    j,=read(d/'launch.json')['tasks']
    data=read(d/j/'scores')
    gate=[]
    for z in 'DH':
        for o in 'ak':
            m=[x for x in data if x['cell'][0]==z and x['cell'][2]==o]
            n=len(m);click=sum(x['click']for x in m)
            assert (n,click)==((200,145) if z=='D' else (400,290))
            y=sum(x['Y']for x in m);v=n-sum(x['I']for x in m);g=sum(x['Y']*x['click']for x in m)
            ok=v*100>=95*n and y>=(95 if z=='D' else 219) and 10*g>=3*click
            gate.append(dict(seed=s,form=z,key=o,n=n,valid=v,agreement=y,clicks=click,hits=g,passed=ok))
    put(W/f'D_{s}.json',gate,True)
    return gate
def replication():
    parents={};names=[]
    for i,ss in enumerate([range(5106,5110),[5110]]):
        d=runD('dparent'+str(i),[task(s,'parent',g)for g,s in enumerate(ss)],4700)
        for j,t in read(d/'launch.json')['tasks'].items():parents[t['seed']]=d/j
    pairs=[(s,c) for s in SEEDS for c in ('complete','deletion','both')]
    for i in range(0,15,4):
        ts=[task(s,c,g,parents[s]) for g,(s,c)in enumerate(pairs[i:i+4])]
        d=runD('dfork'+str(i//4),ts,6100)
        for j,t in read(d/'launch.json')['tasks'].items():
            assert read(d/j/'fit.json')['init']==read(parents[t['seed']]/'fit.json')['last']
        names.append(d.name)
    scores(names,50265)
    subprocess.run([sys.executable,'-Bu',W/'analyze8.py','D',*names],check=True)
def final(gates,passed):
    costs={k:[sum(v[i] for n,v in totals().items() if n[0]==k) for i in range(3)] for k in 'bcd'}
    assert all(v[3]for v in totals().values())
    assert costs['d'][:2]==[1200*(len(gates)//4)+50265*passed,sum(z for z in [3200,3400][:len(gates)//4])+120000*passed]
    decision=dict(gate_passed=passed,calibrated=len(gates)==8,replication=read(W/'decisionD.json') if passed else None,costs=costs)
    put(W/'D_decision.json',decision,True)
    text=['# Coverage study closeout','','B used the reused R panel. C tested 285 AndroidControl screens, with 230 eligible for partial deletion. Only C on Q determines the three prospective families. All outcomes are offline.','', (W/'STAGE_B.md').read_text(),(W/'REPORT8.md').read_text(),'## SmolVLM2 development gate','','| Seed | History | Key | Valid | Agreement | Click hits | Pass |','|---|---|---|---|---|---|---|']
    for a in gates:text.append('| {seed} | {form} | {key} | {valid}/{n} | {agreement}/{n} | {hits}/{clicks} | {passed} |'.format(**a))
    text+=['',(W/'REPLICATION.md').read_text() if passed else 'Stopped after the one permitted calibration. No non-Qwen R replication was run. This development failure does not test the coverage predictions.','','## Resource charges','','| Stage | Generations | Training exposures | GPU hours |','|---|---|---|---|']
    for k,(r,e,h) in costs.items():text.append(f'| {k.upper()} | {r} | {e} | {h:.4f} |')
    text+=['','See restoration8.json for the separate terminal audit.']
    put(W/'FINAL8.md','\n'.join(text)+'\n',True)
def mainD():
    assert (Q/'bc.done').exists() and (W/'REPORT8.md').is_file()
    assert not list(Q.glob('dispatch.d*.json'))
    auditD()
    allg=[]
    for s in [413,414]:
        g=pilot(s)
        allg.extend(g)
        passed=all(x['passed']for x in g)
        if passed:break
    if passed:replication()
    auditD()
    final(allg,passed)
if __name__=='__main__':
    if sys.argv[1:]==['arm']:
        assert not list(Q.glob('dispatch.d*.json'))
        put(W/'manifestD.json',dict(utc=now(),inputs=lockD()),True)
        log('D ready')
    else:mainD()
