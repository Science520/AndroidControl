"""Offline verification of frozen inputs, greedy tokens, outcomes, fits and lease evidence."""
import csv, json, math, hashlib
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import numpy as np
from transformers import AutoTokenizer, GenerationConfig
from safetensors.numpy import load_file
from common4 import BASE

Z=Path(__file__).resolve().parent
R=Z.parents[3]
Q=Z/'private'
B=Z.parent/'history_acl_v4/private'
C=Z.parent/'history_format_v2/private'
KEY=dict(a='action', k='kind', e='event')
FIELDS=dict(click='x y',long_press='x y',scroll='direction',open_app='app_name',
            type='text',home='',back='',wait='')
METRICS='M wrong I W Y free'.split()

def read(f):return json.loads(f.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(f):return sha(f.read_bytes())
def lines(f):
    with f.open() as stream:
        for line in stream:yield json.loads(line)
def unique(items):
    if len(dict(items))!=len(items):raise ValueError
    return dict(items)

def assess(text,o,gold,eos):
    try:d=json.loads(text,object_pairs_hook=unique,parse_constant=lambda _:1/0)
    except (ValueError,ZeroDivisionError,RecursionError):d=None
    obj=eos and isinstance(d,dict)
    wrong=obj and set(KEY.values())&d.keys()!={KEY[o]}
    kind=d[KEY[o]] if obj and not wrong else None
    decl=d.get(KEY[o]) if obj else None
    extra=isinstance(decl,str) and decl in FIELDS and any(k not in [KEY[o]]+FIELDS[decl].split() for k in d)
    status=obj and 'status' in d
    valid=missing=agree=False
    if isinstance(kind,str) and kind in FIELDS:
        keys=set(FIELDS[kind].split())
        missing=not keys.issubset(d)
        valid=set(d)==keys|{KEY[o]}
        agree=kind==gold['action']
        if valid and len(keys)==2:
            valid=all(type(d[k]) in (int,float) and 0<=d[k]<=1 for k in keys)
            agree=valid and agree and math.hypot(d['x']-gold['x'],d['y']-gold['y'])<=.14
        elif valid and keys:
            k,=keys
            valid=isinstance(d[k],str) and (kind!='scroll' or d[k] in ['up','down','left','right'])
            agree=valid and agree and d[k].strip().casefold()==gold[k].strip().casefold()
    else:kind='-'
    return dict(extra=extra,status=status,wait=kind=="wait",A=kind==gold["action"],M=missing,wrong=wrong,I=not valid,W=valid and not agree,Y=valid and agree,
                free=kind in ['back','home','wait'],decl=kind,click=gold['action']=='click')

@lru_cache(None)
def inputs(suite):
    cases=sorted(read(C/'C.cases'),key=lambda x:sha(('v4dev'+x['source_id']).encode()))[:200]
    db={'dev':(cases,read(C/'C.gold'))}
    for k,root in [('N',B),('R',Q)]:db[k]=(read(root/(k+'.cases')),read(root/(k+'.gold')))
    out=[]
    for x in read(Q/suite):
        xs,ys=db[x['folder']]
        u=xs[x['i']]
        assert u['sha']==x['sha']
        sig=sha(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
        out.append((sig,x['folder'],x['i'],x['cell'],ys[u['source_id']]))
    return out

def main():
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    ends=GenerationConfig.from_pretrained(BASE,local_files_only=True).eos_token_id
    ends=set(ends if isinstance(ends,list) else [ends])
    total=0
    for f in sorted(Q.glob('*-1/launch.json')):
        if f.parent.name=='probea0-1':continue
        for j,t in read(f)['tasks'].items():
            if not t['r']:continue
            p=f.parent/j
            from itertools import chain
            previous=lines(Q/'probea0-1'/t['prefix']/'outputs') if 'prefix' in t else []
            replies=chain(previous,lines(p/'outputs'))
            n=0
            for item,row,z in zip(inputs(Path(t['inference']).name),replies,read(p/'scores'),strict=True):
                sig,folder,i,c,y=item
                code,ids,raw=row
                assert sig==code and ids and (folder,i,c)==(z['panel'],z['i'],z['cell'])
                assert len(ids)<=96 and not ends.intersection(ids[:-1]) and (len(ids)==96 or ids[-1] in ends)
                assert tok.decode(ids,skip_special_tokens=True)==raw
                for k,val in assess(raw,c[2],y,ids[-1] in ends).items():
                    assert z[k]==val,(j,n,k)
                n+=1
            assert n==t['r']+(144 if 'prefix' in t else 0)
            total+=n
            print('independent',j,n,total,flush=True)
    assert total==195782
    (Q/'rescore.ok').write_text(str(total))
if __name__=='__main__':main()
