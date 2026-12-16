"""Re-run the pinned selection routine with its only write redirected to an in-memory comparison."""
import sys,ast,time
from pathlib import Path
n=Path(__file__).resolve().parent
j=n/'private'
h=n.parent/'history_resume_20261215'
sys.path.insert(0,str(h))
from protocol import *
import replicate
from experiment import cases
def run():
    orig=get(h/'private/cohort.json')
    def compare(p,data):
        assert p==h/'private/cohort.json' and data==orig
    import inspect
    source=inspect.getsource(replicate.screen_audit)
    assert source.count('return dict(excluded')==1
    source=source.replace('return dict(excluded','return accepted,pool,dict(excluded')
    ns={**vars(replicate),'save':compare}
    exec(compile(source,'pool-replay','exec'),ns)
    print(time.ctime(),'auditing exclusion and all image decisions',flush=True)
    pairs,pool,stats=ns['screen_audit']()
    assert stats==get(h/'replication_inventory.json')['androidcontrol']
    assert len(pairs)==4750 and pairs[:60]==orig['dev'] and pairs[60:1060]==orig['confirm']
    assert len({a.split(':')[1] for a,b in pairs})==4750 and len(set(sum(pairs,[])))==9500
    print(time.ctime(),stats,flush=True)
    save(j/'ordered.json',pairs)
    p=A/'build_data.py'
    record(p,get(h/'audit_inputs.json')[str(p.relative_to(ROOT))])
    f=next(z for z in ast.parse(p.read_text()).body if isinstance(z,ast.FunctionDef) and z.name=='target')
    code={}
    exec(compile(ast.Module([f],[]),str(p),'exec'),code)
    cv=code['target']
    meta={}
    used=set(orig['screens'].values())
    for label,beg in [('A',1060),('B',2060)]:
        records=[]
        refs={}
        for a,b in pairs[beg:beg+1000]:
            seq=sorted(pool[b.split(':')[1]],key=lambda z:z['step_id'])
            cut=min(range(1,len(seq)),key=lambda k:sha('cut-v1|'+seq[k]['source_id']))
            x=seq[cut]
            assert x['source_id']==b and seq[0]['source_id']==a
            for z in [seq[0],x]:
                im=z['screenshot']
                assert im['sha256'] not in used
                used.add(im['sha256'])
                record(ROOT/im['path'],im['sha256'])
            hist=[cv(z) for z in seq[max(0,cut-3):cut]]
            assert hist==[cv(z) for z in seq[:cut]][-3:]
            records.append(dict(source_id=b,goal=x['instruction'],history=hist,path=im['path'],sha=im['sha256']))
            refs[b]=cv(x)
        assert len(records)==len(refs)==1000
        save(j/f'{label}.cases',records)
        save(j/f'{label}.gold',refs)
        meta[label]=dict(begin=beg,end=beg+1000,episodes=len(records),cases=digest(j/f'{label}.cases'),gold=digest(j/f'{label}.gold'))
        print(time.ctime(),label,meta[label],flush=True)
    dev=cases('dev')
    save(j/'dev.cases',[dict(source_id=x['source_id'],goal=x['goal'],history=x['history'],path=x['screenshot'],sha=x['screenshot_sha256'],policy=x['policy']) for x in dev])
    save(j/'dev.gold',{x['source_id']:x['target'] for x in dev})
    save(n/'selection.json',dict(stats=stats,cohorts=meta,ordered=digest(j/'ordered.json'),reproduced_dev_confirm=True,overlap=0))
    print(time.ctime(),'dev',len(dev),flush=True)
if __name__=='__main__':run()
