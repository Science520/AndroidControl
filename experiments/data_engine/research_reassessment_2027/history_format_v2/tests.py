"""Run real scheduling functions against isolated CPU fixtures, no lease calls."""
from v2 import *
import cycle, tempfile
from unittest.mock import patch
from replay import features,floors
from analysis_v2 import recommend,interval,draws,contrasts
import numpy as np
def fail(f):
    try:f()
    except (AssertionError,ValueError,BlockingIOError,cycle.Drain,FileNotFoundError):return
    raise AssertionError('expected rejection')
def run():
    for e in STOP9:assert cut_tokens([7,e,248044,248044],STOP9,248044)==[7,e]
    assert cut_tokens([1]*96,STOP9,248044)==[1]*96
    for x in [[1]*97,[1],[1,248046,248045],[1,248044,248046],[]]:fail(lambda:cut_tokens(x,STOP9,248044))
    y=dict(action='click',x=0,y=0)
    for raw in ['{"action":"click","x":[1,2]}','{"action":"click","x":0,"x":0,"y":0}','{"action":"click","x":true,"y":0}','{"action":"click","x":0,"y":1.1}','{"action":"wait"}<|im_start|>','<think></think>{"action":"back"}']:
        assert features(raw,y)['I']
    assert features('{"action":"click"}',y)['omission'] and features('{"action":"click","x":0.1}',y)['omission']
    for t in ('back','home','wait'):
        g=features(dump(dict(action=t)),y);assert g['no_arg_valid'] and not g['omission'] and not g['I']
    assert features('{"action":"click","x":0.14,"y":0}',y)['Y']
    assert features('{"event":"click"}',y)['alias']
    text=ctext(dict(goal='action',history=[dict(action='type',text='{"action":"action"}')]),'H_kind')
    assert 'Goal: action' in text and '{"kind":"type",' in text and r'\"action\":\"action\"' in text
    print('PASS terminal set, padding, cap, multiple turns, embedded specials, strict parsing, nested text')
    params=[114,114,24,79,5,19,120,32768,True,True]
    assert all(floors(*params).values())
    for i,n in [(0,113),(1,113),(2,23),(3,0),(4,4),(5,0),(7,32769),(8,False),(9,False)]:
        q=params.copy();q[i]=n;assert not all(floors(*q).values())
    e=dict(I_event={'lo':1},I_kind={'pp':1},**{'Y_T_event-T':{'lo':1},'Y_H_event-H':{'lo':-1.99}})
    assert all(recommend(e).values())
    for k,v in e.items():
        f=next(iter(v));h={**e,k:{f:-2 if k.startswith('Y_H') else 0}}
        assert not all(recommend(h).values())
    arr={a:{m:np.zeros((3,1000),int) for m in ['Y','I','omission','action_only_error']} for a in C_ARMS}
    arr['T']['I'][:,:80]=1;arr['H']['I'][:,:20]=1
    assert interval(contrasts(arr,True)['I_event'],draws(1000))['pp']==6
    assert sum(count(ph) for ph in PHASES)==57541
    for ph in ('V','B3','B9','C9'):fail(lambda:permit(ph))
    print('PASS gate floors, negative two boundary, bootstrap signs, 57541 generation maximum nominal, fail closed')
    with tempfile.TemporaryDirectory(dir=P) as td:
        base=Path(td);owner=lock(base/'control')
        fail(lambda:lock(base/'control'))
        owner.close()
        for args in [(60000,1,time.time()+601,1,False),(0,1,time.time()+90,1,False),(0,1,time.time()+900,1,True)]:
            fail(lambda:cycle.budget(*args))
        calls=[]
        def work(ph,k,st):
            cycle.budget(0,247,time.time()+999,1,(base/'STOP_AFTER_PHASE').exists())
            d=base/(ph+'-'+str(k));d.mkdir()
            put(d/'launch.json',dict(requested=247));calls.append(k)
            put(d/'audit.json',dict(success=k==2))
            return k==2
        def mark(ph,k):put(base/f'{ph}.verified',dict(attempt=k));return k
        with patch.multiple(cycle,P=base,launch=work,attempt_dir=lambda ph,k:base/f'{ph}-{k}',mark=mark,proof=lambda ph:read(base/f'{ph}.verified')['attempt'],checkpoint=lambda *a:None):
            assert cycle.phase('dev1',None)==2 and calls==[1,2]
            assert cycle.phase('dev1',None)==2 and calls==[1,2] and cycle.budget_used()==494
            (base/'STOP_AFTER_PHASE').touch()
            fail(lambda:cycle.phase('dev2',None))
            assert calls==[1,2] and cycle.resume_case(True,False,False,1)=='recover'
            assert cycle.resume_case(True,True,False,2)=='block'
        print('PASS CPU simulation of lock exclusion, failed phase, retry, restart without duplicate, stop and hard budget')
    for ph in ('C3','B3',*DEV):
        spec=read(P/f'{ph}-1.spec')
        assert spec==jobs(ph,1) and spec['max_parallel']<=3
        bb=read(P/f'{ph}.bound')
        assert all(v['memory_gib']==40 for v in spec['jobs'])
        assert sum(len(g) for z in spec['jobs'] for g in groups(ph,int(z['argv'][-1]),bb))==count(ph)-(7 if ph in DEV else 0)
        assert digest(P/f'{ph}.bound')==read(F/f'{ph}_tokens.json')['binding']
    for ph in ('C9','B9'):
        parts=[z['id'] for s in range(3) for g in groups(ph,s,bb if len(bb)==7000 else read(P/f'{ph[0]}3.bound')) for z in g]
        assert len(parts)==len(set(parts))==7000
    assert read(F/'C9_text_check.json')['H_event_equal']==1000
    assert all(read(P/(name+'.exit'))==0 for name in ['old3','old9','replay','bind3','bind9','keys'])
    assert read(F/'selection.json')['overlap']==0
    print('PASS all prepared bindings, B7 vs C7, v5 specs, 9B disjoint shard coverage')
    put(F/'tests.json',{'pass':True,'tests':digest(F/'tests.py'),'protocol':digest(F/'protocol.json'),'archived_dev':digest(F/'v1_suffix.json'),'archived_A':digest(F/'A_replay.json')})
if __name__=='__main__':run()
