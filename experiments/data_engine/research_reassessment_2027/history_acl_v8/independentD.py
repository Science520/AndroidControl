"""Offline verification of frozen inputs, greedy tokens, outcomes, fits and lease evidence."""
import csv, json, math, hashlib
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import numpy as np
from transformers import AutoTokenizer, GenerationConfig
from safetensors.numpy import load_file
from common4 import BASE
from render8 import CELLS
from smol8 import SM
CELLS={**CELLS,**{k:k for k in ('D-a','D-k','Haa','Hak','Hka','Hkk')}}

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

def verify(paths,tokenizer,eos):
    cases=sorted(read(C/'C.cases'),key=lambda x:sha(('v4dev'+x['source_id']).encode()))[:200]
    db={'dev':(cases,read(C/'C.gold')),'R':(read(Q/'R.cases'),read(Q/'R.gold'))}
    cache={};total=0
    for name in paths:
        d=Q/name
        for j,u in read(d/'launch.json')['tasks'].items():
            if not u['r']:continue
            p=Path(u['inference'])
            if p not in cache:cache[p]=read(p)
            for z,(sig,ids,raw),r in zip(cache[p],lines(d/j/'outputs'),read(d/j/'scores'),strict=True):
                assert sig==sha(json.dumps(z,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
                assert tokenizer.decode(ids,skip_special_tokens=True)==raw
                assert (z['i'],z['cell'],z['folder'])==(r['i'],r['cell'],r['panel'])
                cases,gold=db[r['panel']];x=cases[r['i']]
                y=gold[x['source_id']]
                a=assess(raw,CELLS[z['cell']][2],y,ids[-1] in eos)
                for k,v in a.items():assert r[k]==v,(j,total,k)
                assert r['tokens']==len(ids)
                total+=1
            print('verified',j,total,flush=True)
    return total
if __name__=='__main__':
    import sys
    tok=AutoTokenizer.from_pretrained(SM,local_files_only=True)
    ends=GenerationConfig.from_pretrained(SM,local_files_only=True).eos_token_id
    assert verify(sys.argv[2:],tok,set(ends if isinstance(ends,list) else [ends]))==int(sys.argv[1])
