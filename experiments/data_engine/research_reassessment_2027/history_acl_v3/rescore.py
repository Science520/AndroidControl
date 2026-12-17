"""Replay generation IDs and score all aligned rows, including malformed responses."""
from protocol3 import *
from stats import independent
import csv
V2=F.parent/'history_format_v2'
NEEDS=dict(click={'x','y'},long_press={'x','y'},scroll={'direction'},type={'text'},open_app={'app_name'})
def uniq(z):
    if len(dict(z))!=len(z):raise ValueError
    return dict(z)
def score(raw,y):
    p=parse(raw)
    hit,t=independent(raw,y)
    assert (bool(p) and T.score(p,y)[1],p.get('action','invalid'))==(hit,t)
    try:o=json.loads(raw,object_pairs_hook=uniq)
    except (ValueError,RecursionError):o=None
    a=o.get('action') if isinstance(o,dict) else None
    if type(a)!=str:a=None
    Y,V,A=int(hit),int(t==y['action']),int(a==y['action'])
    assert Y<=V<=A and Y==A-(A-V)-(V-Y)
    return dict(decl=a,Y=Y,V=V,A=A,AV=A-V,VY=V-Y,I=int(not p),W=int(bool(p) and not hit),missing=int(bool(NEEDS.get(a,set()).difference(o or {}))),free=int(t in ('back','home','wait')),pointer_err=int(t in ('click','long_press') and not hit),far=int(V and t in ('click','long_press') and not hit),alias=int(isinstance(o,dict) and ('event' in o or 'kind' in o)))
def index(data,keys):
    d={x['id']:x for x in data}
    assert len(d)==len(data)==len(keys) and set(d)==set(keys)
    return d
def replay(c,d=None):
    from transformers import AutoTokenizer,GenerationConfig
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    eos=GenerationConfig.from_pretrained(BASE,local_files_only=True).eos_token_id
    ends=set(eos if isinstance(eos,list) else [eos])
    old=c in ('A','C')
    src=(V2/'private' if c=='C' else J) if old else P
    if old:d=src/('C3-1' if c=='C' else 'A')
    else:assert read(d/'audit.json')['verified'] and read(d/'audit.json')['success']
    name='E' if c=='G' else c
    cases=read(src/f'{name}.cases'); gold=read(src/f'{name}.gold')
    arms=ARMS if c=='A' else C_ARMS
    keys={key(0,a,x['source_id']):(i,a) for i,x in enumerate(cases) for a in arms}
    assert len(gold)==len(cases)==len(keys)//7
    if not old:
        b=read(P/f'{name}.bound')
        assert read(P/f'{name}.req')==make(name)
        assert digest(P/f'{name}.bound')==read(F/f'{name}_tokens.json')['binding']
        assert read(P/f'{name}.req')==[dict(id=z['id'],arm=z['arm'],sha=z['sha'],index=z['index'],path=w['path'],text=w['text']) for z,w in zip(b,make(name),strict=True)]
    out=[]; cap=0
    seeds=SEEDS if old else policies(c)
    for s in seeds:
        raw=index(list(rows(d/f'{s}.jsonl')),keys)
        for j,(id0,(i,a)) in enumerate(keys.items()):
            r=raw[id0];x=cases[i];y=gold[x['source_id']]
            assert r['seed']==s and r['sha']==x['sha'] and r['text_hash']==sha(arm_text(x['goal'],x['history'],a) if c=='A' else ctext(x,a))
            if not old:
                z=b[j]
                assert z['id']==id0 and r['binding']==sha(dump(z)) and z['text_hash']==r['text_hash']
                assert r['batch']==min(28,len(keys)-j//28*28) and 0<r['peak']<=r['reserved']<=40*2**30
            ids=r['suffix'];cap+=len(ids)==96
            assert len(ids)==r['tokens'] and 1<=len(ids)<=96 and (len(ids)==96 or ids[-1] in ends) and not ends.intersection(ids[:-1])
            text=tok.decode(ids,skip_special_tokens=True)
            assert text==r['raw']
            out.append(dict(i=i,s=s,a=a,**score(text,y)))
    assert len(out)==len(keys)*len(seeds)
    put(P/f'{c}.metrics',out,True)
    if c=='C':
        m={(x['s'],x['i'],x['a']):x for x in out}
        for x in read(d/'metrics.json'):
            z=m[x['s'],x['i'],x['a']]
            for a,b0 in dict(Y='Y',I='I',A='declared_type_match',V='type_match',missing='omission',free='no_arg_valid',alias='alias',far='far').items():assert z[a]==x[b0]
        def net(f,a='T_kind',b='T'):
            return [sum(m[s,i,a][f]-m[s,i,b][f] for i in range(1000)) for s in seeds]
        checks={a:net('Y',a,'D') for a in ('T','T_event','T_kind')}
        pairs=[(m[s,i,'T'],m[s,i,'T_kind']) for s in seeds for i in range(1000)]
        same=collections.Counter(y['Y']-x['Y'] for x,y in pairs if x['decl'] and x['decl']==y['decl'])
        delta={f:sum(net(f)) for f in ('Y','A','AV','VY','W')}
        assert [sum(x) for x in checks.values()]==[-202,-92,122]
        assert sum(a<0<b for a,b in zip(checks['T'],checks['T_kind']))==2 and checks['T'][2]==4
        assert sum(net('I','T','T_event'))==209 and not any(x['I'] for x in out if x['a'].startswith('H'))
        assert [delta['Y'],delta['A'],delta['W'],same[1],same[-1]]==[324,19,269,321,12]
        for r in csv.DictReader((V2/'transitions.csv').open()):
            loc={'invalid':'I','correct':'Y','valid_wrong':'W'}
            assert int(r['n'])==sum(m[s,i,r['before']][loc[r['source']]]*m[s,i,r['after']][loc[r['destination']]] for i in range(1000) for s in seeds)
        result=dict(n=len(out),delta=delta,signs=checks,same_win=same[1],same_loss=same[-1],event=net('I','T','T_event'),floor=0)
        print(result)
        put(F/'C_replay.json',result,True)
    put(P/f'{c}.checked',dict(metrics=digest(P/f'{c}.metrics'),n=len(out),cap=cap,raw={s:digest(d/f'{s}.jsonl') for s in seeds}),True)
    print('PASS',c,len(out),cap)
if __name__=='__main__':
    for c in sys.argv[1:]:replay(c)
