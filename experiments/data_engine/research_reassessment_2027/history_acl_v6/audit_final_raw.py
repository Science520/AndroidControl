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
    return dict(M=missing,wrong=wrong,I=not valid,W=valid and not agree,Y=valid and agree,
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

def drift(a,b):
    # Frobenius distance between scaled LoRA products via small Gram matrices.
    aa,bb=load_file(a),load_file(b)
    assert aa.keys()==bb.keys()
    x=y=z=0.
    for k in aa:
        if 'lora_A' not in k:continue
        j=k.replace('lora_A','lora_B')
        u,v,w,t=[m.astype(float) for m in (aa[k],aa[j],bb[k],bb[j])]
        x+=np.sum((v.T@v)*(u@u.T))
        y+=np.sum((t.T@t)*(w@w.T))
        z+=np.sum((v.T@t)*(u@w.T))
    assert x*y>0
    return math.sqrt(max(0.,2-4*z/(x+y)))

def main():
    assert __debug__ and read(Q/'driver.exit')==0 and read(Q/'status.json')['state']=='DONE'
    for f,h in read(Z/'manifest.json')['hashes'].items():assert digest(Z/f)==h,f
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    end=GenerationConfig.from_pretrained(BASE,local_files_only=True).eos_token_id
    eos=set(end if isinstance(end,list) else [end])
    table={}; gates={}; count=Counter(); fits=defaultdict(list); distances={}
    for f in sorted(Q.glob('*-1/launch.json')):
        d=f.parent
        audit=read(d/'audit.json')
        tasks=read(f)['tasks']
        assert audit['success'] and audit['verified'] and audit['receipts']==len(tasks)
        assert digest(d/'evidence.json')==audit['evidence']
        for path,h in read(d/'evidence.json').items():assert digest(R/path)==h,path
        assert read(d/'fresh.json')['verified'] and read(d/'after.json')['one_context_per_gpu']
        count['waves']+=1
        for job,t in tasks.items():
            count['jobs']+=1
            suite=Path(t['inference']).name
            seed=t['seed'];arm=t['c'];p=d/job
            if t['n']:
                old=(R/t['fork']).parent
                proof=read(p/'checked.json')
                assert digest(p/'exposures')==proof['exposures'] and digest(p/'outputs')==proof['outputs']
                assert all(digest(p/'3000'/k)==v for k,v in read(p/'3000/manifest.json').items())
                info=read(p/'fit.json')
                assert info['exposures']==t['n']==6000 and info['steps']==1500
                fits[seed].append((info['init'],t['fork'],arm))
                trace=list(lines(old/'exposures'))[6000:12000]
                for a,b in zip(lines(p/'exposures'),trace,strict=True):
                    assert a[0]+1500==b[0] and a[1]==b[1] and a[4:6]==b[4:6]
                    if arm=='complete':assert a[1:]==b[1:]
                    else:assert a[2][0]=='T' and ((a[2][1]==a[2][2])==(arm=='match'))
                    count['exposures']+=1
                if arm=='complete':
                    a=old/'3000/adapter_model.safetensors';b=p/'3000/adapter_model.safetensors'
                    assert digest(a)==read(old/'3000/manifest.json')[a.name]
                    distances[seed]=(digest(a)==digest(b),drift(a,b))
            checks=defaultdict(Counter)
            data=inputs(suite)
            assert len(data)==t['r']
            for (sig,panel,i,c,y),(tag,ids,text),r in zip(data,lines(p/'outputs'),read(p/'scores'),strict=True):
                assert sig==tag and (panel,i,c)==(r['panel'],r['i'],r['cell'])
                assert 0<len(ids)<=96 and not eos.intersection(ids[:-1]) and (len(ids)==96 or ids[-1] in eos)
                assert tok.decode(ids,skip_special_tokens=True)==text
                a=assess(text,c[2],y,ids[-1] in eos)
                assert all(a[k]==r[k] for k in a),(job,i,c)
                group=(suite,seed,arm,panel,c)
                if group not in table:table[group]=Counter()
                table[group].update({k:int(a[k]) for k in METRICS})
                table[group]['n']+=1
                if panel=='dev':
                    checks[c[0]].update(dict(n=1,valid=int(not a['I']),agree=int(a['Y']),click=int(a['click'] and a['Y'])))
                count[suite]+=1
            for z,u in checks.items():
                u['passed']=str(u['valid']>=.95*u['n'] and u['click']>=.3*u['n']*.725 and u['agree']>=(95 if z=='D' else 219))
                gates[suite,seed,arm,z]=u
        print(d.name,dict(count),flush=True)
    for name,tab,keys in [('rates',table,['panel','cell']),('gates',gates,['form'])]:
        for r in csv.DictReader((Z/(name+'.csv')).open()):
            u=tab.pop((r['suite'],int(r['seed']),r['arm'],*(r[k] for k in keys)))
            assert all(str(v)==r[k] for k,v in u.items())
        assert not tab
    assert len(fits)==len(distances)==5
    for triples in fits.values():
        assert len({(a,b) for a,b,c in triples})==1 and sorted(c for a,b,c in triples)==['complete','match','mismatch']
    assert count==dict(waves=14,jobs=55,exposures=90000,event=79440,replica=55400,transfer=194460)
    print('PASS',dict(count),'complete vs fixed at step 3000',distances)
if __name__=='__main__':main()
