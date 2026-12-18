"""Deterministic gate and scheduling logic. The only writer to the dispatch queue."""
from dispatch4 import *
import csv
from analyze4 import write
from score4 import records4
def check():
    a=read(status)
    if stop.exists() or a['state'] in ['BLOCKED','STOPPED','RECOVERY_REQUIRED','DONE'] or time.time()>deadline-21600:raise RuntimeError('safe boundary')
    if time.time()-a['heartbeat_unix']>15:raise RuntimeError('stale scheduler')
def wait(ph):
    d=Q/f'{ph}-1'
    while not (Q/f'dispatch.{d.name}.json.done').exists():
        check();time.sleep(5)
    check()
    assert read(d/'audit.json')['success'] and read(d/'audit.json')['verified'] and check_health()==(True,0)
    return d
def run(ph,plans,timeout,extra):
    check()
    if not (Q/f'dispatch.{ph}-1.json').exists():launch(ph,plans,timeout,extra=extra)
    return wait(ph)
def cpu(script,*args):
    check()
    subprocess.run(['bash',V/'offline.sh','3','../history_acl_v4/'+script,*args],cwd=ROOT,check=True)
def seal(name,files,**kw):
    f=W/(name+'.json')
    x=dict(hashes={str(p.relative_to(W)):digest(p) for p in sorted(set(files))},**kw)
    if f.exists():
        z=read(f);z.pop('utc')
        assert z==x
    else:put(f,dict(utc=now(),**x),True)
    log('sealed',name,digest(f))
    return f
def fitcheck(d):
    a=read(d/'launch.json')
    init=set()
    train=read(Q/'training')
    for j,t in a['tasks'].items():
        p=d/j
        b=read(p/'fit.json');init.add(b['init'])
        plan=read(Q/(str(t['seed'])+'.plans'))[str(t['c'])]
        assert b['exposures']==len(plan)==t['n']
        for r,((i,k),v) in enumerate(zip(plan,records4(p/'exposures'),strict=True)):
            z=train[i];a0,b0=z['entries'][k]
            assert v==[r//4+1,i,k,sha(dump(a0)),sha(dump(b0)),z['pixels'],len(a0),len(b0)]
        cp=p/str(b['steps'])
        assert all(digest(cp/f)==h for f,h in read(cp/'manifest.json').items())
        assert sum(1 for _ in records4(p/'outputs'))==1200
    assert len(init)==1
    log('verified exposure and initialization',d.name,len(plan))
def passed(ds):
    for d in ds:fitcheck(d)
    cpu('score4.py',*[d.name for d in ds])
    gates=[r for d in ds for f in sorted(d.glob('acl4_*')) for r in read(W/(f.name+'.gate.json'))]
    return all(x['ok'] for x in gates),all(x['v']>=.95*x['n'] for x in gates)
def checkpoint(text):
    append(W/'DECISIONS.jsonl',dict(record=text))
    with (W/'CHECKPOINT.md').open('a') as f:f.write('\n'+now()+' '+text+'\n')
    log(text)
def route():
    check()
    pilot=wait('pilot')
    good,valid=passed([pilot])
    if not good and valid:
        checkpoint('Pilot met validity but missed competence. Test undertraining with one full two-pass disposable fit seed 414, no changed renderer or reference. If this also fails use native controls.')
        d=run('calibrate',[(0,414,50,7998,'gate',None)],8200,[W/'IDEAS.md'])
        good,valid=passed([d])
    checkpoint('Development eligibility '+str(good)+'. No further development. Main fits only on pass. Otherwise the native action-only diagnostic replaces the training test.')
    files=[W/f for f in ['LOCK.md','IDEAS.md','FORECAST.md','ACCESS.md','DECISIONS.jsonl','precision.csv','PRIOR_ART.csv','tests.json','split.json','donor.json']]+list(W.glob('*.py'))+list(W.glob('*.gate.json'))+[Q/f for f in ['training','train.index','gate','base.ok','N.cases','N.gold','N.groups','pairs','E.cases','E.groups','native','matched','Nb','Eb','Np','launcher.py']]+list(Q.glob('*.plans'))
    trainlock=seal('TRAIN_LOCK',files,eligible=good,seeds=[4101,4102,4103])
    fits=[];adapters={}
    if good:
        for j,s in enumerate([4101,4102,4103]):
            assert all(digest(W/f)==h for f,h in read(trainlock)['hashes'].items())
            d=run('fit'+str(j),[((i+j)%3,s,c,7998,'gate',None) for i,c in enumerate([25,50,75])],9200,[trainlock])
            fits.append(d)
        good,_=passed(fits)
        for d in fits:
            for job,t in read(d/'launch.json')['tasks'].items():
                cp=d/job/'2000'
                adapters[t['c'],t['seed']]=cp
                files.extend(cp.glob('*'))
    # No hypothesis change or development feedback after training lock.
    assert all(digest(W/f)==h for f,h in read(trainlock)['hashes'].items())
    files+=[trainlock]+list(W.glob('*.gate.json'))
    if good:
        order=[(f,c) for f in ('Nb','Np','Eb') for c in (25,50,75)]+[('matched',50)]
    else:
        order=[('native',0)]
        for s in SEEDS:
            for f in CP(s).glob('adapter*'):files.append(f)
    # External historical checkpoints are bound by relative opaque slot and file hash.
    external={str(s):{f.name:digest(f) for f in CP(s).glob('adapter*')} for s in SEEDS}
    files=[f for f in files if f.is_relative_to(W)]
    elock=seal('EVAL_LOCK',files,passes=good,order=[list(q) for q in order],external=external,reference=digest(V/'private/E.gold'))
    for f,c in order:
        assert all(digest(W/p)==h for p,h in read(elock)['hashes'].items())
        tasks=[]
        for i,s in enumerate([4101,4102,4103] if c else SEEDS):
            cp=adapters[c,s] if c else CP(s)
            if not c:assert all(digest(cp/t)==h for t,h in external[str(s)].items())
            tasks.append((i,s,c,0,f,str(cp.relative_to(ROOT))))
        run(f+str(c),tasks,5500,[elock])
    checkpoint('All locked leases verified. Opening only the complete '+('matched' if good else 'native')+' family. No more GPU jobs.')
    cpu('open4.py')
    check()
    subprocess.run([sys.executable,'-Bu',W/'analyze4.py'],cwd=ROOT,check=True)
    checkpoint('Tables complete. Inspect effects, transition margins and independent raw ID reconstruction. Rebuild the anonymous paper and audit before terminal status.')
    put(Q/'tables.ok',dict(utc=now()),True)
if __name__=='__main__':
    self_lock=lock(Q/'route.lock')
    try:route()
    except BaseException:
        traceback.print_exc()
        log('route halted, inspect flow and budget before any resumption')
        raise
