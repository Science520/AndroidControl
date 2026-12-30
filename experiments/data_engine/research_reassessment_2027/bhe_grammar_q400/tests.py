from core import *
from grammar9 import Open,schema
from render9 import CELLS,KEYS,cut_tokens
import torch
from transformers import AutoTokenizer, PrefixConstrainedLogitsProcessor
tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
g=Open(tok);eos=tok.eos_token_id;pad=tok.pad_token_id
keys=[KEYS[CELLS[c][2]] for c in ('Q5','Q4')]
assert keys==['event','action']
fn=g.mask(keys,5)
heads=[[pad,pad,4,5,6],[2,3,4,5,6]]
def enc(s):return tok.encode(s,add_special_tokens=False)
def reachable(s,i=0,split=False):
    ids=heads[i].copy()
    by={b:t for t,b in g.tokens.items() if len(b)==1}
    for t in ([by[bytes([x])] for x in s.encode()] if split else enc(s))+[eos]:
        if t not in fn(i,torch.tensor(ids)):return False
        ids.append(t)
    assert fn(i,torch.tensor(ids+[pad]))==[eos]
    return True
for i,key in enumerate(keys):
    for op,attrs in [('click',dict(x=0,y=1)),('long_press',dict(y=.0065,x=1.0)),('scroll',dict(direction='right')),
        ('open_app',dict(app_name='Arbitrary 新名😀 \\ "x"')),('type',dict(text='自由🌞/\t\r\n\b\f\\"\\!')),
        ('type',dict(text='')),('back',{}),('home',{}),('wait',{})]:
        obj={key:op,**attrs}
        s=dump(obj) if not attrs else json.dumps(obj,ensure_ascii=False,separators=(',',':'))
        assert reachable(s,i) and reachable(s,i,True),op
        y=dict(action=op,**attrs)
        assert checked_score(s,'ea'[i],y,False)['Y']
    for value in ['0.000001','1.000','0','0.99999','1']:
        for op in ['click','long_press']:
            for a,b in ['xy','yx']:
                assert reachable('{"%s":"%s","%s":%s,"%s":0.1}'%(key,op,a,value,b),i)
    assert reachable(r'{"%s":"type","text":"\u1234\/\n\""}'%key,i)
    log('operations and open-string paths passed',key)
for s in ['{"kind":"home"}','{"event":"click","x":0}','{"event":"home","x":0}',
          '{"event":"home","action":"home"}','{"event":"scroll","direction":"none"}',
          '{"event":"type","text":"x\ny"}','{"event":"back"','{}','{"event":"hover"}']+[
          '{"event":"click","x":'+n+',"y":0}' for n in ['-0.1','1.0001','2','NaN','.2']]:
    assert not reachable(s)
step=PrefixConstrainedLogitsProcessor(fn,1)
for prefix,forbidden in [('',[eos,eos]),('{"',[enc('kind')[0],enc('event')[0]])]:
    batch=torch.tensor([h+enc(prefix) for h in heads])
    logits=torch.zeros((2,len(tok)))
    for i,f in enumerate(forbidden):logits[i,f]=1000
    res=step(batch,logits)
    assert all(torch.isneginf(res[i,f]) and torch.isfinite(res[i]).any() for i,f in enumerate(forbidden))
done=heads[0]+enc('{"event":"home"}')+[eos]
active=heads[1]+enc('{"action":"type","text":"')
n=max(len(done),len(active))
assert fn(0,torch.tensor(done+[pad]*(n-len(done))))==[eos]
assert eos not in fn(1,torch.tensor(active+enc('a')*(n-len(active))))
assert cut_tokens([1,eos,pad],ENDS,pad)==[1,eos] and len(cut_tokens([1]*96,ENDS,pad))==96
for ids in [[1]*95,[1,eos,2],[2]*97]:
    try:cut_tokens(ids,ENDS,pad)
    except AssertionError:continue
    raise RuntimeError('bad termination accepted')
y=dict(action='click',x=0,y=0)
for s,cap,flags in [('{"event":"click","x":0.14,"y":0}',False,['Y','valid','A']),
    ('{"event":"click","x":0.1401,"y":0}',False,['W','A']),
    ('{"event":"click","x":0,"status":"ok"}',False,['M','extra','I']),
    ('{"event":"click","x":0,"y":0,"foo":1}',False,['I','filtered','extra']),
    ('{"event":"home","action":"back"}',False,['I','wrong','extra']),
    ('{"event":"home","event":"home"}',False,['I']),('{"event":"home"}',True,['truncated','I'])]:
    z=checked_score(s,'e',y,cap)
    assert all(z[k] for k in flags)
for stage,n in [('smoke',64),('pilot',200),('production',2000)]:
    sub=subset(stage)
    assert len(sub)==n and len({x['i'] for _,x in sub})==min(400,n//2)
log('PASS negative masks, EOS, padding, cap, scores, selection')
