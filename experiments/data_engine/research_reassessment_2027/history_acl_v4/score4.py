from common4 import *
import math
from stats import independent
needs={'click':{'x','y'},'long_press':{'x','y'},'type':{'text'},'scroll':{'direction'},'open_app':{'app_name'}}
def unique(items):
    if len(dict(items))!=len(items):raise ValueError
    return dict(items)
def invalid(*a):raise ValueError
def score(raw,o,y,cap=False):
    k=KEYS[o];alt=KEYS['k' if o=='a' else 'a']
    err=''
    try:v=json.loads(raw,object_pairs_hook=unique,parse_constant=invalid)
    except (ValueError,RecursionError):v=None
    if cap:err='truncated'
    elif type(v)!=dict:err='malformed'
    elif k not in v or alt in v:err='contract'
    elif v[k] not in T.TYPES:err='unsupported'
    elif needs.get(v[k],set())-v.keys():err='missing'
    elif set(v)!={k}|needs.get(v[k],set()):err='extra'
    elif v[k] in ('click','long_press') and any(type(v[a]) not in (int,float) or not 0<=v[a]<=1 for a in 'xy'):err='coordinates'
    elif v[k]=='scroll' and v['direction'] not in ('left','right','up','down'):err='value'
    elif v[k] in ('type','open_app') and type(v[next(iter(needs[v[k]]))])!=str:err='value'
    decl=v.get(k) if type(v)==dict and not cap and alt not in v else None
    canon={('action' if t==k else t):b for t,b in v.items()} if isinstance(v,dict) and k in v and alt not in v and not cap else {}
    assert T.valid(canon)==(not err)
    Y,d=False,None
    if not err:_,Y,d=T.score(canon,y)
    assert (Y,decl if not err else 'invalid')==independent(T.dumps(canon),y)
    A=decl==y['action'];V0=A and not err
    return dict(M=int(err=='missing'),Y=int(Y),W=int(not Y and not err),I=int(bool(err)),A=int(A),V=int(V0),AV=int(A and not V0),VY=int(V0 and not Y),Y10=int(Y if d is None else d<=.1),Y20=int(Y if d is None else d<=.2),free=int(decl in ('back','home','wait')),wrong=int(err=='contract'),err=err or 'valid')
def scored(folder,fn,xs,gold,tok,ends):
    ins=read(Q/fn)
    result=[]
    for x,(sig,ids,raw) in zip(ins,records4(folder/'outputs'),strict=True):
        assert sig==sha(dump(x)) and ids and len(ids)<=96 and not ends.intersection(ids[:-1]) and (len(ids)==96 or ids[-1] in ends)
        assert tok.decode(ids,skip_special_tokens=True)==raw
        i=x['i'];y=gold[xs[i]['source_id']];cell=x['cell']
        assert x['sha']==xs[i]['sha']
        result.append(dict(i=i,cell=cell,ref=y['action'],donor=x['donor'],**score(raw,cell[2],y,ids[-1] not in ends)))
    return result
def records4(f):
    with f.open() as fp:
        for l in fp:yield json.loads(l)
def tokenizer():
    from transformers import AutoTokenizer,GenerationConfig
    ends=GenerationConfig.from_pretrained(BASE,local_files_only=True).eos_token_id
    return AutoTokenizer.from_pretrained(BASE,local_files_only=True),set(ends if type(ends)==list else [ends])
def gate(m):
    out=[]
    for z in 'DH':
        for o in 'ak':
            r=[x for x in m if x['cell'][0]==z and x['cell'][2]==o]
            n=len(r);click=[x for x in r if x['ref']=='click']
            assert (n,len(click))==((200,145) if z=='D' else (400,290))
            y=sum(x['Y'] for x in r);v=n-sum(x['I'] for x in r);g=sum(x['Y'] for x in click)
            ok=v>=.95*n and y/n>=(315/600 if z=='D' else 716/1200)-.05 and g>=.30*len(click)
            out.append(dict(z=z,o=o,n=n,y=y,v=v,ground=g,click=len(click),ok=ok,errors=dict(collections.Counter(x['err'] for x in r))))
    return out
if __name__=='__main__':
    tok,ends=tokenizer()
    for name in sys.argv[1:]:
        d=Q/name;assert read(d/'audit.json')['success']
        for j in sorted(d.glob('acl4_*')):
            m=scored(j,'gate',[x for i,x in dev()],read(V.parent/'history_format_v2/private/C.gold'),tok,ends)
            g=gate(m);put(W/(j.name+'.gate.json'),g,True)
            print(j.name,g)
