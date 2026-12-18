from common4 import *
import random,csv
from private.launcher import balanced_assignments
def check_plan(pairs,xs):
    assert len(pairs)==len(xs)*6
    for i,x in xs:
        seq=[];match=[]
        for c in [25,50,75]:
            (h,o),(b,p)=[pairs[i,c,j] for j in [1,2]]
            assert {o,p}=={'action','kind'}
            assert {h,b}==({'action','kind'} if x['history'] else {None})
            seq.append(o);match.append(h==o)
        assert len(set(seq))==1 and match==sorted(match)
def make(seed,xs):
    by={x['source_id']:i for i,x in xs}
    assignment={(by[u],c,p):(h,o) for u,c,p,h,o in balanced_assignments([(x['source_id'],len(x['history']),x['target']['action']) for i,x in xs],seed)}
    check_plan(assignment,xs)
    rng=random.Random(seed); plans={25:[],50:[],75:[]};stats=collections.Counter()
    for p in [1,2]:
        order=xs.copy();rng.shuffle(order)
        for j,(i,x) in enumerate(order):
            for c in plans:
                h,o=assignment[i,c,p];h=(h or 'action')[0];o=o[0]
                plans[c].append([i,h+o])
                n=len(x['history']);family=x['target']['action']
                stats[c,p,j//1000,n,family,h if n else '-',o]+=1
    put(Q/f'{seed}.plans',plans,True)
    with (W/f'counts{seed}.csv').open('w') as f:
        out=csv.writer(f);out.writerow('c pass window length target h o rows past_keys'.split())
        for k,v in sorted(stats.items()):out.writerow([*k,v,k[3]*v])
    log('schedules',seed,len(xs))
def bind():
    from bind import proc_load
    tok=proc_load(False).tokenizer
    enc=lambda t:tok.encode(t,add_special_tokens=False)
    def diff(a,b,n):
        assert len(a)==len(b) and sum(x!=y for x,y in zip(a,b))==n,(len(a),len(b),n)
    train=trainset();meta=read(Q/'train.index')
    out=[];lens=[]
    for i,(x,z) in enumerate(zip(train,meta,strict=True)):
        assert z['sha']==x['sha'] and z['source']==sha(x['source_id'])
        if list(z['size'])!=[x['width'],x['height']] or not T.valid(x['target']):out.append(None);continue
        row=dict(grid=z['grid'],pixels=z['pixels'],entries={})
        for h in 'ak':
            for o in 'ak':
                prompt=z['frame'].replace('V4_PLACEHOLDER',render(x,'H'+h+o+'b'))
                y=T.dumps(rename(x['target'],o))+'<|im_end|>\n'
                a,b=enc(prompt),enc(y)
                assert a+b==enc(prompt+y) and 0<len(a)<len(a+b)<2048
                assert tok.decode(b)==y and b[-2]==tok.eos_token_id
                assert a.count(tok.convert_tokens_to_ids('<|image_pad|>'))==int(__import__('math').prod(z['grid']))//4
                row['entries'][h+o]=[a,b]
                lens.append(len(a+b))
        d=row['entries']
        for o in 'ak':
            a,b=d['a'+o];e,f=d['k'+o];diff(a,e,len(x['history']));assert b==f
            diff(d[o+'a'][0],d[o+'k'][0],1);diff(d[o+'a'][1],d[o+'k'][1],1)
        out.append(row)
        if i%500==0:log('bound',i)
    put(Q/'training',out,True)
    log('bound',len(out),min(lens),max(lens))
if __name__=='__main__':
    meta=read(Q/'train.index')
    xs=[(i,x) for i,x in enumerate(trainset()) if list(meta[i]['size'])==[x['width'],x['height']] and T.valid(x['target'])]
    make(413,sorted(xs,key=lambda y:sha('pilot'+y[1]['source_id']))[:1600])
    for s in [4101,4102,4103]:make(s,xs)
    bind()
