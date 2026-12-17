"""CPU-only regression tests and real exclusive-lock checks. Never touches the live lease API."""
from protocol3 import *
import cycle,tempfile
from unittest.mock import patch
from inference import ci,weights,report,np
from rescore import score,index
def fail(fn):
    try:fn()
    except (AssertionError,ValueError,BlockingIOError,cycle.Drain,FileNotFoundError):return
    raise AssertionError('expected rejection')
def run():
    y=dict(action='click',x=0,y=0)
    for t in ['not json','{"action":"click","x":[1,2]}','{"action":"click","x":0,"x":0,"y":0}','{"action":"click","x":true,"y":0}','{"action":"click","x":0,"y":1.1}']:
        assert score(t,y)['I']
    assert score('{"action":"click"}',y)['AV'] and score('{"action":"click"}',y)['missing']
    for t in ('back','home','wait'):
        a=score(dump(dict(action=t)),y);assert a['free'] and a['W'] and not a['missing']
    assert score('{"action":"click","x":0.14,"y":0}',y)['Y']
    assert score('{"action":"click","x":0.15,"y":0}',y)['VY']
    fail(lambda:index([],['x']));fail(lambda:index([dict(id=1)]*2,[1,2]))
    x=np.array([[100.,0],[100.,0],[0.,0],[-100.,0]])
    ix=np.random.default_rng(20261217).integers(4,size=(20000,4))
    assert np.allclose(x[ix].mean(1),np.vstack([w@x for w in weights(4)]))
    assert ci(x)[0]['est']==25 and ci(x)[1]['hi']==0 and report('test',{'x':np.empty((0,3))})[0]['n']==0
    assert np.array_equal(np.array([1,3,2,4])[[1,0,3,2]],np.array([3,1,4,2]))
    assert cycle.resume_case(True,False,False,1)=='recover'
    assert cycle.resume_case(True,True,False,2)=='block'
    fail(lambda:cycle.budget(59999,2,time.time()+6000,100,False))
    fail(lambda:cycle.budget(0,1,time.time()+99,100,False))
    fail(lambda:cycle.budget(1,1,time.time()+6000,100,True))
    with tempfile.TemporaryDirectory(dir=P) as td:
        base=Path(td)
        lk=lock(base/'lock');fail(lambda:lock(base/'lock'))
        path=base/'E-1';path.mkdir()
        put(path/'launch.json',dict(requested=7));put(path/'v5.exit',0);put(path/'lease','fixture')
        calls=[]
        def recover(d,st):
            assert d==path;calls.append('drain')
            put(d/'audit.json',dict(success=True))
            return True
        def mark(ph,k):put(base/'E.verified',dict(attempt=k));return k
        with patch.multiple(cycle,P=base,attempt_dir=lambda ph,k:base/f'{ph}-{k}',launch=lambda *a:1/0,drain=recover,mark=mark,checkpoint=lambda *a:None,proof=lambda ph:read(base/'E.verified')['attempt']):
            assert cycle.phase('E',None)==cycle.phase('E',None)==1 and calls==['drain'] and cycle.budget_used()==7
            (base/'STOP_AFTER_PHASE').touch();fail(cycle.stop_check)
    for ph in PHASES:
        spec=read(P/f'{ph}-1.spec')
        assert spec==jobs(ph,1) and len(spec['jobs'])==spec['max_parallel']<=3 and all(x['memory_gib']==40 for x in spec['jobs'])
        assert read(P/f'{cohort(ph)}.req')==make(cohort(ph))
        if ph in PROBES:
            a=read(P/f'{ph}.bound');assert len(a)*6*3+18==count(ph)
            for v in a:
                for q in v['query'].values():assert len(q['tails'][0])==len(q['tails'][1])==1 and q['tails'][0]!=q['tails'][1]
        else:assert sum(len(g) for s in policies(ph) for g in groups(ph,s,read(P/f'{cohort(ph)}.bound')))==count(ph)
    costs={ph:count(ph) for ph in PHASES}
    assert sum(costs.values())==42440 and max(costs['P1'],costs['P2'])<=5000
    print('PASS parsing, IDs, intervals, stop, interruption, recovery, exclusive lock, prompt bindings and technical costs',costs)
    put(F/'tests.json',dict(tests=digest(F/'tests.py'),costs=costs,**{'pass':True}),True)
if __name__=='__main__':run()
