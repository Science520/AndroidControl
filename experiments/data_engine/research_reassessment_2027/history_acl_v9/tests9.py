from render9 import *
from grammar9 import check,Open
from score9 import measure,renamed
from transformers import AutoTokenizer
from pathlib import Path
K=W.parent/'history_acl_v8/private'
tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
a=Open(tok)
seen=set()
for name,folder in [('C',V.parent/'history_format_v2/private'),('R',K),('Q',K),('Q2',Q)]:
    gold=read(folder/(name+'.gold'))
    cases=read(folder/(name+'.cases'))
    log('reachable',name,check(tok,[gold[x['source_id']] for x in cases]))
    for obj in [gold[x['source_id']] for x in cases]:
        from grammar9 import canonical
        for key in ['action','event']:
            b=b''
            for t in tok.encode(canonical(obj,key),add_special_tokens=False)+[tok.eos_token_id]:
                state=(key,*a.state(b))
                pair=(state,t)
                if pair not in seen:
                    assert t in a.next(*state)
                    seen.add(pair)
                b+=a.tokens.get(t,b'')
log('verified mask transitions',len(seen))
for i,x in enumerate(read(K/'Q.cases')):
    for item in x['history']:
        def row(f):return row9(item,'a',f,random.Random(i))
        assert json.loads(row('So'))==json.loads(row('Sw'))==item
        assert row('So')==T.dumps(json.loads(row('S')))
        assert row('SC')==row('Sw') and list(json.loads(row('Sw')))==list(item)
        assert len(json.loads(row('XT')))==len(item)+1
        assert len(json.loads(row('X2')))==len(item)+2
        assert list(json.loads(row('X1')))[1]=='status'
assert not TRAIN.keys()&HELD.keys()
assert not TRAIN.keys()&{k for k,v in SPECIFIC.values()}
for c in ['C1','C2']:
    assert renamed('{"event":"click","px":0,"py":0}','e',dict(action='click',x=0,y=0),False)['Y']==1
    assert renamed('{"event":"click","x":0,"y":0}','e',dict(action='click',x=0,y=0),False)['M']==1
n=0
cases=read(K/'Q.cases');gold=read(K/'Q.gold')
for p in sorted(K.glob('cref*-1/acl8_*/scores')):
    for z,line in zip(read(p),(p.parent/'outputs').open()):
        if z['panel']!='Q':continue
        _,ids,text=json.loads(line)
        r=measure(text,CELLS[z['cell']][2],gold[cases[z['i']]['source_id']],ids[-1] not in (151643,151645))
        assert all(z[k]==v for k,v in r.items())
        n+=1
        if n==1000:break
    if n==1000:break
assert n==1000
log('scorer matches',n)
