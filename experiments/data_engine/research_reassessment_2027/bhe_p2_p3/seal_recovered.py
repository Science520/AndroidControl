"""Validate coverage, assignments, tensor signatures and generation suffixes without gold."""
from grid import *
from interruption import evidence
from collections import Counter
def seal(stage):
    files={};models=read(D/'models');totals=Counter();seen={};ident=Counter();diff=Counter()
    attempts={}
    for path in (D/'attempts').glob(stage+'-*'):
        if (path/'no_handoff').exists():
            assert not (path/'intent.json').exists()
            continue
        r=evidence(path);t=read(path/'task.json');t['gpu']=r['physical']
        assert r['same_identity'] and r['contexts_restored'] and min(r['util'][-2:])>0
        attempts[path.name]=t
    for m in MODELS:
        data=read(D/(m+'.inputs'))['panels']
        plan=plans(m,data,stage)
        for s in seeds(m)[:1 if stage=='smoke' else None]:
            gpu=set()
            for name,a,n,h in expected(m,s,plan,stage):
                f=D/stage/(m+str(s))/(name+'.json')
                rec=read(f);b=plan[n];p=b['panel']
                t=attempts[rec['attempt']];gpu.add(t['gpu'])
                conf=read(D/t['lock'])
                assert t['model']==m and s in t['seeds'] and digest(D/t['lock'])==t['config']
                assert rec['sig']==sha(dump([t['config'],name,a,h,b,models[m+str(s)+a]['weight']]))
                assert [rec[k] for k in ('model','seed','arm','cell','panel','width','block')]==[m,s,a,h,p,b['width'],b['block']]
                assert [r['i'] for r in rec['rows']]==b['ix']
                assert rec['hash']==sha(dump(rec['rows']))
                for r in rec['rows']:
                    i=r['i'];ids=r['ids'];ends=set(conf['stops'][m])
                    assert 0<len(ids)<=96 and not ends.intersection(ids[:-1]) and r['cap']==(ids[-1] not in ends)
                    assert not r['cap'] or len(ids)==96
                    sig=(m,s,a,p,i,sha(dump(data[p][i]['inputs'][h])))
                    if sig in seen:
                        label='repeat' if seen[sig][0]==h else 'identical'
                        ident[m,label]+=1;diff[m,label]+=int(ids!=seen[sig][1])
                    seen[sig]=(h,ids)
                    totals[m]+=1
                if rec['solo'] is not None:
                    ident[m,'solo']+=1;diff[m,'solo']+=int(rec['solo']!=rec['rows'][0]['ids'])
                files[str(f.relative_to(D))]=digest(f)
            assert len(gpu)==1
    assert set(files)=={str(f.relative_to(D)) for f in (D/stage).glob('*/*.json')}
    assert sum(totals.values())==(1152 if stage=='smoke' else 239784)
    assert not any(diff[m,'repeat'] for m in MODELS)
    if stage=='production':
        prefix=read(D/'interruption.seal')
        assert len(prefix)==26229 and all(files[f]==h for f,h in prefix.items())
        assert {v['gpu'] for v in attempts.values() if 'physical_slot' in v}==set(range(4))
    put(D/(stage+'.seal'),files)
    put(D/(stage+'.checks'),[dict(model=m,test=h,n=v,different=diff[m,h]) for (m,h),v in ident.items()])
    log(stage,totals,len(files),ident,diff)
if __name__=='__main__':seal(sys.argv[1])
