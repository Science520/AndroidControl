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
def check():
    from transformers import AutoTokenizer,GenerationConfig
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    ends=GenerationConfig.from_pretrained(BASE,local_files_only=True).eos_token_id
    if type(ends)==int:ends=[ends]
    complete=read(Q/'complete.json');data={};total=0;caps=0
    for f,c in read(W/'EVAL_LOCK.json')['order']:
        g='E' if f=='Eb' else 'N';cases=read(Q/(g+'.cases'))
        truth=read((Q if g=='N' else V/'private')/(g+'.gold'))
        d=Q/f'{f}{c}-1'
        ins={sha(dump(r)):r for r in read(Q/f)}
        for s,j in enumerate(sorted(d.glob('acl4_*'))):
            m=read(Q/(j.name+'.metrics'))
            lookup={(x['i'],x['cell'],x['donor']):x for x in m}
            assert len(lookup)==len(ins)
            seen=set()
            with (j/'outputs').open() as file:
                for line in file:
                    h,ids,t=json.loads(line)
                    assert h not in seen;seen.add(h)
                    stop=ids[-1] in ends
                    caps+=not stop
                    assert (stop or len(ids)==96) and not any(i in ends for i in ids[:-1])
                    assert tok.decode(ids,skip_special_tokens=True)==t
                    x=ins[h];i=x['i'];k=x['cell']
                    a=lookup[i,k,x['donor']]
                    v=decide(t,truth[cases[i]['source_id']],k[2],stop)
                    assert v==(a['M'],a['I'],a['Y'])
                    if x['donor']==None:data[f,c,s,i,k]=v
                    total+=1
            assert seen==set(ins)
    checks={}
    for f in complete['sets']:
        if f=='matched':continue
        table=list(csv.DictReader((W/f'{f}_effects.csv').open()))
        n=490 if f=='Eb' else 562
        if f=='native':
            for t in 'bp':
                d=[sum(sign*data[f,0,s,i,k+t][2] for s in range(3) for k,sign in [('Haa',1),('Taa',-1),('Hka',-1),('Tka',1)])/3 for i in range(n)]
                r,=[r for r in table if r['instruction']==t and r['metric']=='Y.interaction']
                checks[f+t]=100*sum(d)/n
                assert abs(checks[f+t]-float(r['est']))<1e-7
        else:
            for endpoint,ix in [('M',0),('Y',2),('I',1)]:
                for metric,coeff in [('theta',{25:-1,75:1}),('50.K',{50:1})]:
                    d=[sum(w*(1 if h==o else -1)*(1 if z=='T' else -1)*data[f,c,s,i,z+h+o+f[1]][ix] for c,w in coeff.items() for s in range(3) for h in 'ak' for o in 'ak' for z in 'HT') for i in range(n)]
                    r,=[r for r in table if r['metric']==metric and r['endpoint']==endpoint]
                    val=sum(d)*100/(6*n)
                    assert abs(val-float(r['est']))<1e-7
                    checks[f+endpoint+metric]=val
    put(W/'second.json',dict(raw=total,caps=caps,checks=checks),True)
    log('independent score',total,caps)
if __name__=='__main__':check()
