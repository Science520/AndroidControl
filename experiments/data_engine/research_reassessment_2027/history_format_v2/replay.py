"""Independent suffix, schema, ID and score checks after complete restoration."""
from v2 import *
from stats import independent
import numpy as np
REQ={'click':{'x','y'},'long_press':{'x','y'},'type':{'text'},'open_app':{'app_name'},'scroll':{'direction'}}
def features(text,truth):
    def unique(pairs):
        if len(dict(pairs))!=len(pairs):raise ValueError
        return dict(pairs)
    p=parse(text)
    ok,t=independent(text,truth)
    assert (ok,t)==(bool(p) and T.score(p,truth)[1],p.get('action','invalid'))
    try:o=json.loads(text,object_pairs_hook=unique)
    except (ValueError,RecursionError):o={}
    if type(o)!=dict:o={}
    action=o.get('action') if type(o.get('action'))==str else ''
    missing=bool(REQ.get(action,set())-set(o))
    pointer=t in ('click','long_press')
    return dict(Y=int(ok),I=int(not p),omission=int(missing),action_only_error=int(missing and len(o)==1),
        no_arg_valid=int(t in ('back','home','wait')),alias=int('event' in o or 'kind' in o),
        event_key=int('event' in o),kind_key=int('kind' in o),type_match=int(t==truth['action']),
        declared_type_match=int(action==truth['action']),wrong_pointer=int(pointer and not ok),
        far=int(pointer and truth['action']==t and not ok),wrong_launch=int(t=='open_app' and not ok),
        wrong_wait=int(t=='wait' and not ok),wrong_click=int(t=='click' and not ok))
def floors(u,f,click,ref,named,launch,n,peak,clean,restored):
    return dict(U2=100*u>=95*n,flag=100*f>=95*n,click=ref>0 and 100*click>=30*ref,
            launch=launch>0 and named*19>=5*launch,headroom=peak<=32768,no_oom=clean,
            restoration=restored,denominators=ref>0 and launch>0)
def replay(ph,k):
    assert os.environ['CUDA_VISIBLE_DEVICES']==''
    if ph in ('B3','B9'):
        for z in ['B3','B9']:proof(z)
    d=attempt_dir(ph,k)
    gpu=read(d/'audit.json')
    assert gpu['verified'] and gpu['success']
    is9=nine(ph)
    from transformers import AutoTokenizer,GenerationConfig,AutoConfig
    model=BASE9 if is9 else BASE
    tok=AutoTokenizer.from_pretrained(model,local_files_only=True)
    if is9:
        ends={tok.eos_token_id,AutoConfig.from_pretrained(model,local_files_only=True).text_config.eos_token_id}
        assert ends==STOP9
    else:
        eos=GenerationConfig.from_pretrained(model,local_files_only=True).eos_token_id
        ends=set(eos if type(eos)==list else [eos])
    c=cohort(ph);cases=read(P/f'{c}.cases');gold=read(P/f'{c}.gold')
    req=make(c)
    assert req==read(P/f'{c}.req') and len(cases)==len(gold)
    b=read(P/f'{ph}.bound')
    assert digest(P/f'{ph}.bound')==read(F/f'{ph}_tokens.json')['binding']
    for r,m in zip(req,b,strict=True):
        assert all(r[z]==m[z] for z in ('id','arm','index','sha')) and m['text_hash']==sha(r['text'])
    checks={};seen=set();out=[];timing=[];hits=0
    peak=max(z['peak_gpu_memory_mib'] for z in gpu['jobs'])
    def verify(x,z,s):
        assert (x['id'],x['seed'],x['binding'],x['sha'],x['text_hash'])==(z['id'],s,sha(dump(z)),z['sha'],z['text_hash'])
        ids=x['suffix']
        assert len(ids)==x['tokens'] and 1<=len(ids)<=96 and (len(ids)==96 or ids[-1] in ends)
        assert not any(t in ends for t in ids[:-1])
        text=tok.decode(ids[:-1] if is9 and ids[-1] in ends else ids,skip_special_tokens=not is9)
        assert x['raw']==text and x['reserved']>=x['peak']>0 and x['e2e']>=x['seconds']>0
        sid=cases[z['index']]['source_id']
        assert x['id']==key(0,z['arm'],sid)
        return features(text,gold[sid])
    for job in jobs(ph,k)['jobs']:
        s=int(job['argv'][-1]);path=d/f'{s}.jsonl'
        checks[str(s)]=digest(path)
        lines=list(rows(path))
        expected=[(z,len(g)) for g in groups(ph,s,b) for z in g]
        for x,(z,width) in zip(lines,expected,strict=True):
            policy=0 if is9 else s
            rowid=(policy,z['id'])
            assert rowid not in seen and x['batch']==width
            seen.add(rowid)
            metrics=verify(x,z,s)
            out.append(dict(i=z['index'],s=policy,a=z['arm'],**metrics))
            peak=max(peak,x['reserved']/2**20)
            timing.append([x['seconds'],x['e2e'],x['tokens']]);hits+=int(x['tokens']==96)
        log(ph,s,len(lines),'rows redecoded')
    assert len(seen)==len(out)==len(req)*(1 if is9 else 3)
    fixture={}
    if ph in DEV:
        more=read(d/'batch7.json')
        assert len(more)==7
        scores=[verify(x,z,0) for x,z in zip(more,b[:7],strict=True)]
        peak=max(peak,max(x['reserved'] for x in more)/2**20)
        fixture=dict(n=7,exact=sum(x['suffix']==y['suffix'] for x,y in zip(more,lines[:7])),
            decisions_equal=sum(x['Y']==y['Y'] for x,y in zip(scores,out[:7])),
            validity_equal=sum(x['I']==y['I'] for x,y in zip(scores,out[:7])))
    put(d/'metrics.json',out,True)
    result=dict(phase=ph,n=len(out),fixture=fixture,outputs=checks,peak_mib=peak,
        metrics=digest(d/'metrics.json'),timing_median_p95=np.quantile(timing,[.5,.95],axis=0).tolist(),cap=hits)
    if ph in DEV or ph=='V':
        u=f=click=ref=named=launch=0
        for z in out:
            v=cases[z['i']]
            truth=gold[v['source_id']]['action']
            if z['a']=='U2':
                u+=1-z['I']
                if truth=='click':ref+=1;click+=z['Y']
            else:
                assert z['a']==v['policy']
                f+=1-z['I']
                if truth=='open_app' and z['a']=='S2':launch+=1;named+=z['Y']
        if ph in DEV:assert (ref,launch)==(79,19)
        chk=floors(u,f,click,ref,named,launch,len(cases),peak,gpu['success'],gpu['verified'])
        result.update(U2=u,flag=f,click=click,ref=ref,named=named,launch=launch,states=len(cases),checks=chk)
        result['pass']=all(chk.values())
    put(d/'replay.json',result,True)
    log(ph,'PASS independent ID, termination, parser and scoring parity',len(out))
if __name__=='__main__':replay(sys.argv[1],int(sys.argv[2]))
