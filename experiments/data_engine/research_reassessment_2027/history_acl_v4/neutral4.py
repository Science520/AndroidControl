from common4 import *
from bind import proc_load
tok=proc_load(False).tokenizer
data=read(Q/'control')
for y in data:
    if y['cell'][-1]!='n':continue
    old=tok.decode(y['ids'],skip_special_tokens=False,clean_up_tokenization_spaces=False)
    new=old.replace('Read the following sentence carefully.','Read the following sentence very carefully.')
    assert sha(old)==y['text'] and new!=old and old.count('Read the following sentence carefully.')==1
    a=tok.encode(new,add_special_tokens=False)
    assert len(a)==len(y['ids'])+1
    y['text']=sha(new);y['ids']=a
assert all(len(r['ids'])==len(data[i+1]['ids']) for i,r in enumerate(data) if r['cell'][-1]=='r')
put(Q/'matched',data,True)
log('matched separator',len(data))
