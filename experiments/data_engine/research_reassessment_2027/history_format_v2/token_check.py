"""CPU-only alias and stop-token tests with the pinned 9B tokenizer before any GPU outcome."""
from v2 import *
from bind import proc_load
assert os.environ['CUDA_VISIBLE_DEVICES']==''
p=proc_load(True)
tok=p.tokenizer
assert tok.eos_token_id==248046 and tok.pad_token_id==248044
assert decode(tok,[248045,248046],STOP9,True)=='<|im_start|>'
assert decode(tok,[248045,248044],STOP9,True)=='<|im_start|>'
b=read(P/'C.req')
totals=collections.Counter()
for i in range(0,len(b),7):
    if i%1400==0:log(i,'9B token check')
    group=b[i:i+7]
    strings=[z['text'] for z in group]
    ids=tok(strings,add_special_tokens=False)['input_ids']
    a={z['arm']:q for z,q in zip(group,ids)}
    assert all(tok.decode(q,skip_special_tokens=False,clean_up_tokenization_spaces=False)==t for t,q in zip(strings,ids))
    for src in ('T','H'):
        for alias in ('event','kind'):
            dest=src+'_'+alias
            if len(a[src])==len(a[dest]):
                totals[dest+'_equal']+=1
                totals[dest+'_changed_tokens']+=sum(x!=y for x,y in zip(a[src],a[dest]))
put(F/'C9_text_check.json',dict(totals),True)
print(totals)
