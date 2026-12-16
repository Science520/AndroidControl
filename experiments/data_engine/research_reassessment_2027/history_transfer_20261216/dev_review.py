"""Recount the two dev interfaces with independent schema checks and a pointer error split."""
from development9 import *
import csv

def replay(raw,truth,native):
    if native:
        def unique(pairs):
            if len(pairs)!=len(dict(pairs)):raise ValueError()
            return dict(pairs)
        try:
            p=json.loads(raw,object_pairs_hook=unique)
            if type(p)==dict and p.get('action') in ('long_press','click'):
                if any(type(p.get(a))!=int or not 0<=p[a]<=1000 for a in 'xy'):
                    return False,'invalid'
                raw=dump(dict(p,x=p['x']/1000,y=p['y']/1000))
        except (ValueError,TypeError,RecursionError):
            return False,'invalid'
    return independent(raw,truth)

def test():
    base=[114,114,24,5,32768,True]
    assert all(dev_gate(*base).values())
    for i,x in enumerate([113,113,23,4,32769,False]):
        v=base.copy()
        v[i]=x
        assert sum(dev_gate(*v).values())==5
    g={'action':'click','x':.5,'y':.5}
    for native in [True,False]:
        for x,valid in [(-1,False),(500 if native else .5,True),(1001,False)]:
            assert replay(dump(dict(action='click',x=x,y=x)),g,native)==(valid,'click' if valid else 'invalid')
        for raw in ['{"action":"wait","action":"wait"}','<think>abc</think>{"action":"wait"}','{}']:
            assert replay(raw,g,native)==(False,'invalid')
    print('PASS dev floors, native and normalized coordinates, duplicate keys, visible reasoning')

def review():
    gate=get(N/'gate_dev.json')
    assert digest(N/'gate_dev.json')==get(N/'gate_dev_digest.json')['sha256']
    q,proof=validated('dev')
    assert gate['proof']==proof
    cases=get(J/'dev.cases')
    gold=get(J/'dev.gold')
    assert len(cases)==len(gold)==120
    result=[]
    for tag,native in [('common',False),('native',True)]:
        d=get(J/'dev'/f'diagnostics_{native}.json')
        dids={(z['id'],z['arm']) for z in d}
        expected=set()
        for name in ['U2','flag']:
            v=dict(interface=tag,arm=name,n=120,valid=0,correct=0,clicks=0,named=0,
                ref_click_bad_schema=0,ref_click_other_action=0,ref_click_far=0,
                wrong_pointer_proposals=0,wrong_launches=0,wrong_waits=0,
                invalid_bad_json=0,invalid_coordinate=0,invalid_other=0,limit_hits=0)
            for z in cases:
                sid=z['source_id']
                truth=gold[sid]
                target=truth['action']
                x=q[key(0,'U2' if name=='U2' else z['policy'],sid),0,native]
                raw=x['raw']
                good,t=replay(raw,truth,native)
                pred=to_unit(raw) if native else parse(raw)
                assert t==pred.get('action','invalid') and good==(bool(pred) and T.score(pred,truth)[1])
                v['valid']+=int(bool(pred))
                v['correct']+=int(good)
                v['limit_hits']+=int(x['tokens']==96)
                if target=='click':
                    if good:v['clicks']+=1
                    elif not pred:v['ref_click_bad_schema']+=1
                    elif t!='click':v['ref_click_other_action']+=1
                    else:v['ref_click_far']+=1
                if z['policy']=='S2' and target=='open_app' and good:v['named']+=1
                if not pred:
                    try:p=json.loads(raw)
                    except ValueError:v['invalid_bad_json']+=1
                    else:
                        if type(p)==dict and p.get('action') in ('click','long_press') and any(
                            type(p.get(k)) not in ((int,) if native else (int,float)) or not 0<=p[k]<=(1000 if native else 1) for k in 'xy'):
                            v['invalid_coordinate']+=1
                        else:v['invalid_other']+=1
                if not good:
                    if t in ('click','long_press'):v['wrong_pointer_proposals']+=1
                    if t=='open_app':v['wrong_launches']+=1
                    if t=='wait':v['wrong_waits']+=1
                    if not pred or t in ('click','long_press') or target in ('click','long_press'):expected.add((x['id'],name))
            assert v['clicks']+sum(v[k] for k in v if k.startswith('ref_click_'))==79
            assert v['valid']+sum(v[k] for k in v if k.startswith('invalid_'))==120
            assert all(v[k]==val for k,val in gate[tag][name].items())
            result.append(v)
        assert expected==dids and len(dids)==len(d)
        c=gate[tag]
        assert c['checks']==dev_gate(c['U2']['valid'],c['flag']['valid'],c['U2']['clicks'],c['flag']['named'],gate['peak_mib'],get(N/'dev_gpu.json')['success'])
    assert gate['pass']==all(gate['common']['checks'].values())
    with (N/'dev_review.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(result[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(result)
    print('PASS 480 dev decisions and error ledger')
if __name__=='__main__':
    test()
    if sys.argv[1:]!=['test']:review()
