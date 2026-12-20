"""Four-card continuation of the original paired study. Run only after the handoff."""
from cycle import sealed,seal,fitlist
from wide_route import *
from follow5 import script,safe
from extras import custom,two

arms=['fixed','all_four']
keys=['E1','L2','E2','L3','E3','L4','E4','P']
def wording():
    # Base projection for the remaining 9B wave, evaluations, optional calibration,
    # diagnostics and controls. Account for the two overlapping wording workers once.
    t=totals()
    h=sum(x[2] for x in t.values())
    n=562 if h+1.25*(4*4.0+4.0+1.5+3.0+1.5+5.2)<=116.5 else 128
    put(Q/'grammar',dump([r for r in read(B4/'Nb') if r['i']<128 and r['cell'] in ['Haab','Taab']]),True)
    files=[W/a for a in ['EXTRA.md','conditions.py','extras.py','grammar.py','constrained.py','wording.csv','EVAL_LOCK_s.json','FOUR_GPU.md','wide_batch.py','wide_supp.py']]+[Q/f for f in ['controls','noveldev','novel','empty','grammar']]+[Q/('w'+k) for k in keys]
    for j,parts in enumerate([keys[:4],keys[4:]]):
        items=[]
        for code in parts:items.extend(read(Q/('w'+code))[:10*n])
        assert len(items)==40*n
        put(Q/f'words{j}',dump(items),True)
        files.append(Q/f'words{j}')
    return seal('EXTRA_LOCK',files,n=n)
def mixed(seq):
    return [plan(0,*seq[-1],15996,'gate','q'),
            custom(1,'fixed','words0'),custom(2,'all_four','words0'),
            plan(3,501,'dev',3200,'gate','t')]
def evalplans(seq,cp):
    for i,start in enumerate(range(0,len(seq),4)):
        yield i,[plan((j+i+1)%4,s,arm,0,'Nb','q',cp[s,arm]) for j,(s,arm) in enumerate(seq[start:start+4])]
def resume():
    safe()
    seq=fitlist('q',5)
    fl=W/'TRAIN_LOCK_q.json'
    sealed(fl)
    assert read(fl)['order']==[list(p) for p in seq]
    dirs=[]
    for i in range(3):
        d=Q/f'qfit{i}-1'
        tasks=read(d/'launch.json')['tasks']
        expected=[plan((j+i)%3,s,arm,15996,'gate','q') for j,(s,arm) in enumerate(seq[3*i:3*i+3])]
        assert list(tasks.values())==sorted(expected,key=lambda t:t['gpu'])
        assert read(d/'audit.json')['verified'] and read(d/'audit.json')['success']
        if not all((d/job/'checked.json').is_file() for job in tasks):auditfit(d)
        dirs.append(d)
    files=[W/f for f in ['other.py','FAMILIES.md','family.py','prepare5.py','checkgate.py','route5.py','base_t.json']]
    tech=run('ttech501',[plan(3,501,'tech',32,'speed','t')],2400,files)
    auditfit(tech)
    ext=wording()
    sealed(fl)
    sealed(ext)
    last=run('qfit3',mixed(seq),20500,[fl,ext,*files])
    auditfit(last)
    dirs.append(last)
    qgate(seq,dirs,fl)
    return last,ext
def qgate(seq,dirs,fl):
    which='q';n=5;eval_timeout=4600
    passed=True;cp={};initialize={};fingerprints={};fs=[fl]
    for d in dirs:
        passed=gates(d,which)[0] and passed
        for job,t in read(d/'launch.json')['tasks'].items():
            if t['base']!=which:continue
            p=d/job;fit=read(p/'fit.json');s=t['seed'];k=t['c']
            assert fit['init']==initialize.setdefault(s,fit['init'])
            assert digest(p/'exposures')==read(p/'checked.json')['exposures']
            assert digest(p/'3999/adapter_model.safetensors')==read(p/'checked.json')['adapter']
            cp[s,k]=str((p/'3999').relative_to(ROOT))
            fs.extend([p/'checked.json',p/'3999/adapter_model.safetensors',W/(job+'.gate.json')])
            fingerprints[s,k]=p
    assert len(cp)==n*2 and len(set(initialize.values()))==n
    for s in sorted(initialize):
        a,b=[fingerprints[s,k] for k in ['fixed','all_four']]
        changed=0
        for r,(x,y) in enumerate(zip(records(a/'exposures'),records(b/'exposures'),strict=True)):
            assert x[:2]==y[:2] and x[2][1]==y[2][1] and x[4:]==y[4:]
            if x[2]!=y[2]:assert r>=7998 and x[3]!=y[3];changed+=1
            else:assert x[3]==y[3]
        assert changed==6448
    el=seal('EVAL_LOCK_'+which,fs,gate_passed=passed,order=seq,n=562)
    if not passed:
        log('family gate closed',which)
        return
    outputs={}
    for i,ps in evalplans(seq,cp):
        sealed(el)
        d=run(f'{which}eval{i}',ps,eval_timeout,[el])
        for job,t in read(d/'launch.json')['tasks'].items():
            p=d/job/'outputs'
            assert sum(1 for _ in records(p))==5620
            outputs[str(p.relative_to(Q))]=digest(p)
    put(Q/(which+'.completed'),dict(outputs=outputs,n=n,gate=digest(el)),True)
    log('family complete',which,n)
def tgate(last):
    good,valid=gates(last,'t')
    if valid and not good:
        if allow(totals(),1200,3400,15250/3600,15250,deadline,False):
            last=run('tdev502',[plan(3,502,'dev',3400,'gate','t')],14800,[W/'base_t.json',W/'family.py',W/'FAMILIES.md'])
            auditfit(last)
            good,valid=gates(last,'t')
        else:log('calibration exceeds remaining budget')
    put(Q/'t.eligible',dict(passed=good,valid=valid,last=last.name),True)
def remainder(ext):
    sealed(ext)
    n=read(ext)['n']
    put(Q/'wdev',dump(read(Q/'noveldev')+read(Q/'empty')),True)
    two('exdev','wdev',1600,[ext])
    script('wide_supp.py','dev',which='s')
    both=read(W/'event_gate.json')['both']
    put(Q/'additional',dump(read(Q/'controls')+(read(Q/'novel') if both else [])),True)
    two('excontrol','additional',3400,[ext])
    two('exgrammar','grammar',1650,[ext,W/'grammar.py'],True)
    two('exword1','words1',14000 if n==562 else 4600,[ext])
    script('wide_supp.py','parse',which='s')
    script('wide_supp.py','summarize')
def finish():
    owner=lock(Q/'follow.lock')
    last,ext=resume()
    safe()
    sealed(W/'TRAIN_LOCK_q.json')
    sealed(W/'EVAL_LOCK_q.json')
    script('ledger5.py','final')
    if read(W/'EVAL_LOCK_q.json')['gate_passed']:
        assert read(Q/'q.completed')['n']==5
        script('recheck.py','q',which='q')
        script('stats5.py','q')
        script('verify_panel.py','q')
    else:
        assert not (Q/'q.completed').exists()
        log('9B gate failure, no selection or test inference')
    safe()
    tgate(last)
    safe()
    if allow(totals(),63392,0,5.1,10100,deadline,False):
        script('tests5.py')
        script('free5.py',which='s')
    else:log('probes deferred by budget')
    safe()
    remainder(ext)
    safe()
    script('ledger5.py','final')
    safe()
    put(Q/'finish.json',dict(state='DONE'),True)
    for _ in range(120):
        if read(status)['state']=='DONE':
            assert read(status)['holders_ok'] and read(status)['cleanup_verified']
            assert check_health()==(True,0)
            (Q/'witness.stop').touch()
            log('verified final restoration')
            return
        time.sleep(2)
    raise RuntimeError('terminal snapshot pending')
if __name__=='__main__':finish()
