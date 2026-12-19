"""Independent from score4. Reconstruct raw strict, omission and interactions from output IDs."""
from common4 import *
import csv,math,numpy as np
def decide(text,truth,o,stop):
    def unique(p):
        if len(set(k for k,v in p))!=len(p):raise ValueError
        return dict(p)
    try:
        obj=json.loads(text,object_pairs_hook=unique,parse_constant=lambda _:1/0)
        key='action' if o=='a' else 'kind'
        assert stop and isinstance(obj,dict) and {'action','kind'}&set(obj)=={key}
        kind=obj.pop(key)
        fields={'click':'x y','long_press':'x y','type':'text','open_app':'app_name','scroll':'direction','back':'','wait':'','home':''}[kind].split()
    except (TypeError,AssertionError,ValueError,KeyError,ZeroDivisionError):return 0,1,0
    miss=int(any(k not in obj for k in fields))
    ok=set(fields)==set(obj)
    same=kind==truth['action']
    if ok and len(fields)==2:
        ok=all(type(x) in (int,float) and 0<=x<=1 for x in obj.values())
        same=ok and same and math.hypot(*(obj[k]-truth[k] for k in fields))<=.14
    if ok and len(fields)==1:
        k,=fields;v=obj[k]
        ok=type(v)==str and (kind!='scroll' or v in ['up','down','left','right'])
        same=ok and same and v.strip().casefold()==truth[k].strip().casefold()
    return miss,int(not ok),int(ok and same)
def same_type(raw,key,eos):
    if not eos:return None
    try:
        def unique(p):
            if len(dict(p))!=len(p):raise ValueError
            return dict(p)
        d=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:1/0)
        if type(d)!=dict or set(d).intersection({'action','kind'})!={key}:return None
        a=d[key];return a if a in T.TYPES else None
    except (RecursionError,ValueError,TypeError,ZeroDivisionError):return None
def replay(which):
    from family import stops
    from transformers import AutoTokenizer
    from score4 import score,records4
    tok=AutoTokenizer.from_pretrained(base_path(which),local_files_only=True)
    ends=set(stops(which,tok));done=read(Q/(which+'.completed'))
    assert done['gate']==digest(W/f'EVAL_LOCK_{which}.json') and read(W/f'EVAL_LOCK_{which}.json')['gate_passed']
    xs=read(B4/'N.cases');truth=read(B4/'N.gold');inputs=read(data_path(which)/'Nb')
    assert len(xs)==562 and len(inputs)==5620
    results=[]
    for rel,h in done['outputs'].items():
        fp=Q/rel
        assert digest(fp)==h
        task=read(fp.parent.parent/'launch.json')['tasks'][fp.parent.name]
        point=task['seed'],task['c']
        m=[]
        for n,(x,(sig,ids,txt)) in enumerate(zip(inputs,records4(fp),strict=True)):
            c=x['cell'];o=c[2]
            assert x['i']==n//10 and c==matrix()[n%10] and sig==sha(dump(x)) and xs[x['i']]['sha']==x['sha']
            y=truth[xs[x['i']]['source_id']]
            stop=ids[-1] in ends
            assert not ends.intersection(ids[:-1]) and len(ids)<=96 and (stop or len(ids)==96)
            text=tok.decode(ids[:-1] if which=='q' and stop else ids,skip_special_tokens=which!='q')
            assert txt==text
            a=score(txt,o,y,not stop)
            assert decide(text,y,o,stop)==(a['M'],a['I'],a['Y'])
            assert a['I']+a['W']+a['Y']==1
            k=same_type(text,KEYS[o],stop)
            m.append(dict(i=x['i'],cell=c[:3],decl=k if k else '-',**a))
        put(fp.parent/'scores',dump(m),True)
        results.append([*point,str((fp.parent/'scores').relative_to(Q)),digest(fp.parent/'scores')])
        log('verified output IDs and independent score',*point,len(m))
    assert len(results)==done['n']*2==len({tuple(r[:2]) for r in results})
    put(Q/f'{which}.scores',sorted(results),True)
if __name__=='__main__':replay(sys.argv[1])
