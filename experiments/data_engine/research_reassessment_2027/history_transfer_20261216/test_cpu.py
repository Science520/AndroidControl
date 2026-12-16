from development import *
from audit_gpu import check
def reject(f):
    try:f()
    except (AssertionError,ValueError,KeyError):return
    raise AssertionError('bad record accepted')
def test():
    for name in ('launch.sh','start.sh'):
        subprocess.run(['bash','-n',N/name],check=True)
    for a,b in [('detail','detail'),('A','B3')]:
        assert subprocess.run(['bash',N/'launch.sh',a,b]).returncode!=0
    p=dict(pp=5.,lo=0.01,seeds=[1.,2.,12.])
    assert gate(p,p,True)['pass']
    for bad in (dict(pp=4.999999),dict(lo=0.),dict(seeds=[1,0,14]),dict(seeds=[1,-1,15])):
        assert not gate({**p,**bad},p,True)['pass']
    assert not gate(p,{**p,'lo':0},True)['pass'] and not gate(p,p,None)['pass']
    assert all(dev_gate(114,114,24,5,32768,True).values())
    for z in [(113,114,24,5,32768,True),(114,114,23,5,32768,True),(114,114,24,4,32768,True),(114,114,24,5,32769,True)]:
        assert not all(dev_gate(*z).values())
    x=np.zeros((3,1000),int);x[:,:50]=1
    assert estimate(x,draws(1000))['pp']==5
    assert estimate(x-x,draws(1000))['hi']==0
    print('PASS launcher refusal, equality +5, zero lower bounds, missing verification, nonpositive seeds, development floors and paired bootstrap')
    r=dict(id='example',text='one',sha='abc')
    y=dict(id='example',text_hash=sha('one'),seed=1,raw='x',sha='abc')
    assert align([y],[r],1)=={'example':'x'}
    for bad in [[],[y,y],[dict(y,sha='bad')],[dict(y,id='wrong')],[dict(y,seed=2)],[dict(y,text_hash='bad')]]:
        reject(lambda:align(bad,[r],1))
    reject(lambda:align([y],[r,r],1))
    for raw in ['','null','{}','{"action":"wait","action":"back"}','{"action":"wait"} trailing','{"action":"click","x":true,"y":0}','{"action":"click","x":1.1,"y":0}','{"action":"scroll"}','{"action":"click","x":NaN,"y":1}']:
        assert not parse(raw) and independent(raw,{'action':'wait'})==(False,'invalid')
    for a in (0,500,1000):
        assert to_unit(dump(dict(action='click',x=a,y=a)))['x']==a/1000
    assert not to_unit(dump(dict(action='click',x=1001,y=0)))
    for f in [0.14,0.140001]:
        raw=dump(dict(action='click',x=f,y=0));target=dict(action='click',x=0,y=0)
        assert classify(raw,target)[0]==independent(raw,target)[0]==(f==0.14)
    print('PASS duplicate IDs, bad image/text/seed, strict malformed outputs and coordinate fixtures')
    assert arm_text('g',[dict(action='click',x=0.1,y=0.2)],'H')=='Goal: g\nPrevious actions:\n1. {"action":"click","x":0.1,"y":0.2}\nChoose the next action.'
    assert all('SECRET' not in arm_text('g',[dict(action='back'),dict(action='type',text='SECRET')][:1],a) for a in ARMS)
    ordered=get(J/'ordered.json')
    for ph,start in [('A',1060),('B3',2060)]:
        c=ph[0]
        req=requests(c)
        rec=get(J/f'{c}.cases')
        assert [r['source_id'] for r in rec]==[z[1] for z in ordered[start:start+1000]]
        bound=get(J/f'{ph}.bound')
        assert len(bound)==len(req) and get(J/f'{c}.req')==req
        for x,b in zip(req,bound):
            assert set(x)=={'id','text','path','sha'} and b['text_hash']==sha(x['text']) and b['id']==x['id'] and x['sha']==b['sha']
        for i,x in enumerate(rec):
            assert set(x)=={'history','source_id','goal','sha','path'}
            win=x['history'];assert 1<=len(win)<=3
            assert all(T.valid(a) for a in win)
            t=[z['text'] for z in req[i*7:i*7+7]]
            for k,arm in enumerate(ARMS[:3]):assert t[k]==prompt(x['goal'],arm)
            for a,b,hist in [(3,5,win),(4,6,[{'action':v['action']} for v in win])]:
                assert t[a]==T.user_text(dict(goal=x['goal'],history=hist),'goal_history')
                assert t[b]==T.user_text(dict(goal=x['goal'],history=hist[::-1]),'goal_history')
                assert (t[a]==t[b])==(hist==hist[::-1])
                assert sorted(map(dump,hist))==sorted(map(dump,hist[::-1]))
        for s in SEEDS:assert sum(map(len,groups(ph,s,bound)))==7000
        assert len({z['id'] for s in range(3) for g in groups('B9',s,bound) for z in g})==7000
        assert int(common(ph).sum())==get(N/f'{ph}_tokens.json')['counts']['common']
        assert get(J/f'{ph}.spec')==spec(ph)
        print('PASS',ph,len(req),'bindings, prefix-only inputs, serializer, reversal, shard pairing, common',common(ph).sum())
    check('A',False)
    print('PASS live witness before lease')
if __name__=='__main__':test()
