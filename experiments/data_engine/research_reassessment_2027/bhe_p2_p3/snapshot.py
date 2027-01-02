"""Validate and seal the exact observed prefix. Exports never fill a missing response."""
from grid import *
from formats import *
from measure import strict,tests
from collections import Counter
from interruption import evidence
def capture(root):
    setup('q')
    from transformers import AutoTokenizer
    from render9 import cut_tokens
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    cfg=read(D/'freeze2.json');models=read(D/'models');files={};runs=[];checks=[];saw=set()
    verified=set()
    for m in MODELS:
        data=read(D/(m+'.inputs'))['panels'];plan=plans(m,data,'production')
        other=read(D/(m+'.sealed')) if m!='q' else {}
        repeated=changed=0
        for s in seeds(m):
            folder=D/'production'/(m+str(s))
            existing={f.name for f in folder.glob('*.json')};hit={};cards=set()
            for j,(name,a,n,h) in enumerate(expected(m,s,plan,'production')):
                f=folder/(name+'.json');b=plan[n];p=b['panel']
                if f.name not in existing:
                    assert j>=len(existing) and m=='q'
                    continue
                rel=str(f.relative_to(D));z=read(f);job=D/'attempts'/z['attempt']
                t=read(job/'task.json');intent=read(job/'intent.json')
                assert t['config']==digest(D/'freeze2.json') and digest(job/'task.json')==intent['task']
                assert s in t['seeds'] and m==t['model'] and t['stage']=='production'
                card=intent['card'];i=t.get('physical_slot',t['gpu'])
                if t.get('mode')=='shared-v1':
                    if job not in verified:
                        evidence(job);verified.add(job)
                else:assert card==read(D/'assignment.json')[i]
                cards.add(card['uuid'])
                assert z['sig']==sha(dump([t['config'],name,a,h,b,models[m+str(s)+a]['weight']]))
                assert [z[k] for k in ['arm','seed','model','panel','block','cell','width']]==[a,s,m,p,b['block'],h,b['width']]
                assert z['hash']==sha(dump(z['rows'])) and [v['i'] for v in z['rows']]==b['ix']
                files[rel]=digest(f)
                if m!='q':assert files[rel]==other[rel]
                assert z['model']==m and z['arm']==a and z['seed']==s
                for row in z['rows']:
                    k=(m,s,a,h,p,row['i']);assert k not in saw;saw.add(k)
                    suffix=row['ids']
                    if m=='q':
                        assert 0<len(suffix)<=96 and not set(suffix[:-1]).intersection(ENDS)
                        assert not row['cap'] or len(suffix)==96
                        assert suffix==cut_tokens(suffix,ENDS,tok.pad_token_id) and row['cap']==(suffix[-1] not in ENDS)
                        assert tok.decode(suffix,skip_special_tokens=True)==row['text']
                    sig=(a,p,row['i'],sha(dump(data[p][row['i']]['inputs'][h])))
                    if sig in hit:
                        repeated+=1;changed+=int(hit[sig]!=suffix)
                    hit[sig]=suffix
                runs.append([rel,len(z['rows'])])
            assert len(cards)<=1
        checks.append(dict(model=m,test='identical',n=repeated,different=changed))
        log('verified',m,len(files),len(saw))
    assert all(files[k]==v for k,v in read(D/'interruption.seal').items())
    if verified:
        prefix=read(D/'snap1/production.seal')
        assert all(files[k]==v for k,v in prefix.items())
        assert len(saw)==239784 and len(files)==30672
    put(root/'native_checks',checks);put(root/'production.seal',files)
    put(root/'observed',dict(n=len(saw),shards=len(files),seal=digest(root/'production.seal'),date=stamp()))
def join(root,old):
    assert not os.environ.get('CUDA_VISIBLE_DEVICES')
    tests(True)
    ledger=read(root/'production.seal')
    assert digest(root/'production.seal')==read(root/'observed')['seal']
    cases=read(D/'cases');refs=read(D/'references')
    def trial(m,p,s,a,h,i,b,text,cap,suffix):
        x=cases[p][i];gold=refs[p][x['source_id']]
        z=strict(text,'R' if h=='N' else h,gold,cap,x['history'],True)
        return dict(model=m,panel=p,seed=s,arm=a,cell=h,i=i,block=b,output=sha(dump(suffix)),**z)
    def produce():
        prior={};n=0
        for m in 'get':prior.update({tuple(k):v for k,v in read(D/(m+'.block'))})
        for f,d in ledger.items():
            assert digest(D/f)==d
            r=read(D/f)
            for v in r['rows']:
                k=(r['model'],r['panel'],r['seed'],r['arm'],r['cell'],v['i'])
                z=trial(*k,r['block'],v['text'],v['cap'],v['ids'])
                if k[0]!='q':assert all(z[u]==w for u,w in prior.pop(k).items())
                n+=1;yield z
        assert n==read(root/'observed')['n'] and not prior
    put(root/'scores.jsonl',''.join(dump(v)+'\n' for v in produce()))
    assert digest(old/'scores.jsonl')=='da526ee93c88e0d566ac5f5233117ad42d36a2092a6245ae822aed245384ab23'
    prior={(r['seed'],r['arm'],r['cell'],r['i']):r for r in rows(old/'scores.jsonl')}
    assert len(prior)==35952
    archived=[]
    for f,d in read(old/'production.seal').items():
        assert digest(old/f)==d
        r=read(old/f)
        for v in r['rows']:
            k=(r['seed'],r['arm'],v['cell'],v['i'])
            x=prior.pop(k)
            z=trial('q','A',*k,2,v['text'],v['cap'],v['ids'])
            for t in 'A Y I W M filtered status Y10 Y20'.split():assert x[t]==z[t],t
            assert x['extra']==z['E'] and x['truncated']==z['cap']
            if k[2]!='N':archived.append(z)
    assert not prior and len(archived)==35296
    put(root/'reused.jsonl',''.join(dump(z)+'\n' for z in archived))
    put(root/'scores.seal',{f:digest(root/f) for f in ('production.seal','scores.jsonl','reused.jsonl')})
    log('scores sealed')
if __name__=='__main__':
    root=Path(sys.argv[2]);root.mkdir(exist_ok=True)
    if sys.argv[1]=='seal':capture(root)
    elif sys.argv[1]=='score':join(root,Path(sys.argv[3]))
    else:raise ValueError
