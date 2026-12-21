from common4 import *
def trie(tok):
    from itertools import product
    tree={}
    strings=set()
    for x in trainset():
        a=x['target']
        if a['action'] in ('type','open_app'):strings.add(T.dumps(a))
    for a in ['click','long_press']:
        for x,y in product(range(101),repeat=2):strings.add(T.dumps(dict(action=a,x=x/100,y=y/100)))
    for d in ['up','down','left','right']:strings.add(T.dumps(dict(action='scroll',direction=d)))
    for a in ['home','wait','back']:strings.add(T.dumps(dict(action=a)))
    for text in sorted(strings):
        t=tree;seq=tok.encode(T.dumps(rename(json.loads(text),'e')),add_special_tokens=False)
        if len(seq)>=96:continue
        for tid in seq:t=t.setdefault(tid,{})
        t[tok.eos_token_id]={}
    return tree
def constraint(tree,width,tok):
    def allowed(index,ids):
        t=tree
        for i in ids[width:].tolist():
            if i in (tok.eos_token_id,tok.pad_token_id):return [tok.eos_token_id]
            t=t[i]
        return list(t)
    return allowed
