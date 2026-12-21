from score4 import *
from render8 import CELLS
from smol8 import SM
CELLS={**CELLS,**{k:k for k in ('D-a','D-k','Haa','Hak','Hka','Hkk')}}
def measure(text,o,y,cap):
    try:v=json.loads(text,object_pairs_hook=unique,parse_constant=invalid)
    except (ValueError,RecursionError):v=None
    k=KEYS[o]
    conflict=isinstance(v,dict) and (v.keys()&set(KEYS.values()))!={k}
    if conflict and not cap:
        t=score('{}',o,y)
    else:t=score(text,o,y,cap)
    t['decl']=v[k] if not cap and isinstance(v,dict) and not conflict and v[k] in T.TYPES else '-'
    assert t['wrong']==int(conflict and not cap)
    assert t['M']<=t['I'] and t['Y']+t['I']+t['W']==1
    # Independent flags allow both a missing and a surplus field.
    declared=v.get(k) if not cap and isinstance(v,dict) else None
    t['extra']=int(isinstance(declared,str) and declared in T.TYPES and bool(set(v)-{k}-needs.get(declared,set())))
    t['status']=int(not cap and isinstance(v,dict) and 'status' in v)
    t['wait']=int(t['decl']=='wait')
    return t
def main(paths):
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(SM,local_files_only=True)
    eos={49279}
    db={'dev':([x for i,x in dev()],read(V.parent/'history_format_v2/private/C.gold'))}
    for k,b in [('R',Q)]:db[k]=read(b/(k+'.cases')),read(b/(k+'.gold'))
    cache={}
    for name in paths:
        d=Q/name;assert read(d/'audit.json')['success']
        for job,t in read(d/'launch.json')['tasks'].items():
            if not t['r']:continue
            f=Path(t['inference'])
            if f not in cache:cache[f]=read(f)
            out=[]
            for x,(sig,ids,raw) in zip(cache[f],records4(d/job/'outputs'),strict=True):
                assert sig==sha(dump(x)) and ids and len(ids)<=96 and not eos.intersection(ids[:-1]) and (len(ids)==96 or ids[-1] in eos)
                assert tok.decode(ids,skip_special_tokens=True)==raw
                panel=x['folder'];cases,gold=db[panel];u=cases[x['i']]
                assert x['sha']==u['sha']
                y=gold[u['source_id']]
                z=measure(raw,CELLS[x['cell']][2],y,ids[-1] not in eos)
                z['shown']=('unknown' if z['decl']=='-' else 'yes' if z['decl'] in {r['action'] for r in u['history']} else 'no')
                z['tokens']=len(ids)
                out.append(dict(panel=panel,i=x['i'],cell=x['cell'],click=y['action']=='click',**z))
            assert len(out)==t['r']
            put(d/job/'scores',dump(out),True);log('parsed',job,len(out))
if __name__=='__main__':main(sys.argv[1:])
