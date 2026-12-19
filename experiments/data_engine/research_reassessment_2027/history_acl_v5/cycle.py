"""Idempotent advancement only after matching job, gate, exposure and device receipts."""
from route5 import *
def seal(fn,files,**kw):
    f=W/f'{fn}.json'
    put(f,dict(hashes={os.path.relpath(a,W):digest(a) for a in sorted(set(files))},**kw),True)
    return f
def sealed(f):
    assert all(digest(W/k)==h for k,h in read(f)['hashes'].items())
def grouped(items):
    return [items[i:i+3] for i in range(0,len(items),3)]
def fitlist(which,n):
    out=[]
    for i in range(n):
        for arm in (('fixed','all_four') if i%2==0 else ('all_four','fixed')):
            out.append((5101+i,arm))
    return out
def devmodels(bases):
    ready=[]
    for m in bases:
        if (W/f'base_{m}.json').exists():
            ready.append(m)
    assert ready==list(bases)
    files=[W/f for f in ['other.py','FAMILIES.md','family.py','prepare5.py','checkgate.py','route5.py']]+[W/f'base_{m}.json' for m in ready]
    for c,seed,n,inp,t in [('tech',501,32,'speed',2400),('dev',501,3200,'gate',14800),('dev',502,3400,'gate',14800)]:
        if not ready:break
        name=''.join(ready)+c+str(seed)
        ps=[plan(i,seed,c,n,inp,m) for i,m in enumerate(ready)]
        if seed==502 and sum(v[1] for v in totals().values())+n*len(ps)>500000:break
        d=run(name,ps,t,files)
        auditfit(d)
        if c=='tech':continue
        more=[]
        for m in ready:
            good,valid=gates(d,m)
            log('development',m,seed,good,valid)
            if not good and valid and seed==501:more.append(m)
            else:put(Q/f'{m}.eligible',dict(passed=good,valid=valid,last=d.name),True)
        ready=more
def run_family(which,n,fit_timeout,eval_timeout):
    assert read(Q/f'{which}.eligible')['passed']
    assert (which=='s' and n==10) or (which!='s' and n in [3,5])
    seq=fitlist(which,n)
    files=[W/f for f in ('LOCK.md','data.json','dispatch5.py','schedule.py','route5.py','cycle.py','design5.py','checkgate.py','family.py','score4.py','FAMILIES.md','worker4.py' if which=='s' else 'other.py')]+[Q/f'{which}.eligible']+[Q/f'{s}.plans' for s,_ in seq]
    if which!='s':files.append(W/f'base_{which}.json')
    files.extend(data_path(which)/f for f in ('training','gate','Nb'))
    fl=seal('TRAIN_LOCK_'+which,files,order=seq,model=which,gate='C',panel='N',n=562)
    dirs=[]
    for i,group in enumerate(grouped(seq)):
        ph=f'{which}fit{i}'
        sealed(fl)
        ps=[plan((j+i)%3,s,arm,15996,'gate',which) for j,(s,arm) in enumerate(group)]
        d=run(ph,ps,fit_timeout,[fl])
        dirs.append(d)
        if not all((d/job/'checked.json').exists() for job in read(d/'launch.json')['tasks']):auditfit(d)
    passed=True;cp={};initialize={};fingerprints={};fs=[fl]
    for d in dirs:
        passed=gates(d,which)[0] and passed
        for job,t in read(d/'launch.json')['tasks'].items():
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
    for i,group in enumerate(grouped(seq)):
        sealed(el)
        ps=[plan((j+i+1)%3,s,arm,0,'Nb',which,cp[s,arm]) for j,(s,arm) in enumerate(group)]
        d=run(f'{which}eval{i}',ps,eval_timeout,[el])
        for job,t in read(d/'launch.json')['tasks'].items():
            p=d/job/'outputs'
            assert sum(1 for _ in records(p))==5620
            outputs[str(p.relative_to(Q))]=digest(p)
    put(Q/(which+'.completed'),dict(outputs=outputs,n=n,gate=digest(el)),True)
    log('family complete',which,n)
if __name__=='__main__':
    if sys.argv[1]=='development':devmodels(sys.argv[2])
    else:run_family(sys.argv[1],*map(int,sys.argv[2:]))
