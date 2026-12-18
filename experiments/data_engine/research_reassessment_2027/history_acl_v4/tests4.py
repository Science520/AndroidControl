from flow4 import *
import tempfile
from plan4 import check_plan
with tempfile.TemporaryDirectory(dir=Q) as tmp:
    f=Path(tmp)/'journal';s=f.parent/'STOP_AFTER_PHASE'
    assert resume_case(totals(f),'x')=='new'
    append(f,dict(name='x',req=9,train=16,reserve=1))
    assert resume_case(totals(f),'x')=='recover'
    append(f,dict(name='x',actual=.02))
    assert resume_case(totals(f),'x')=='verify'
    s.touch()
    assert not allow(totals(f),0,0,0,1,deadline,s.exists())
    for a in [(350000,0,0),(0,128000,0),(0,0,96)]:assert not allow(totals(f),*a,1,deadline,False)
    assert not allow({},0,0,0,10,time.time()+5,False)
    a=lock(f)
    try:b=lock(f)
    except BlockingIOError:pass
    else:raise ValueError
    import guard4
    old=guard4.tail
    guard4.tail=lambda _:dict(at=0,age=0,original=True,supervisor=True,cards=[])
    assert not check_health()[0]
    guard4.tail=old
    assert check_health()==(True,0)
    try:check_plan({(1,c,p):('action','action') for c in (25,50,75) for p in (1,2)},[(1,dict(history=[1]))])
    except AssertionError:pass
    else:raise ValueError
tr=read(Q/'training')
assert len(tr)==4000 and tr.count(None)==1
assert len(read(Q/'speed'))==48
assert len(read(Q/'gate'))==1200
assert not (.94>=.95 and .6>=.55)
for s in [413,4101,4102,4103]:
    ps=read(Q/f'{s}.plans')
    for seq in zip(*ps.values(),strict=True):
        assert len({(i,k[1],sha(dump(tr[i]['entries'][k][1]))) for i,k in seq})==1
        assert len({(len(tr[i]['entries'][k][0]),tr[i]['pixels']) for i,k in seq})==1
put(W/'tests.json',dict(passed=True,tests='incomplete lease, audited resume, stale heartbeat, lock, stop, limits, broken pairing, gate arithmetic, target and grid schedule'),True)
