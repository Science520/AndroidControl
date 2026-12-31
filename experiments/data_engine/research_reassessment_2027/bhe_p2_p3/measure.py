"""Strict validation in the requested vocabulary, with an independent v9 cross-check."""
from formats import *
import math
REQ=dict(click={'x','y'},long_press={'x','y'},scroll={'direction'},type={'text'},open_app={'app_name'},back=set(),home=set(),wait=set())
def parse(text):
    def uniq(xs):
        if len(dict(xs))!=len(xs):raise ValueError
        return dict(xs)
    def finite(s):
        v=float(s)
        if not math.isfinite(v):raise ValueError
        return v
    try:v=json.loads(text,object_pairs_hook=uniq,parse_float=finite,parse_constant=finite)
    except (ValueError,RecursionError):return None
    return v if isinstance(v,dict) else None

def strict(text,h,y,cap=False,history=(),cross=False):
    key='action' if h in P2 else 'event'
    new=h in P3 and h.endswith('N')
    alt=MAP if new else {}
    obj=None if cap else parse(text)
    d={} if obj is None else obj
    conflict=obj is not None and d.keys()&{'action','kind','event'}!={key}
    op=d.get(key);known=isinstance(op,str) and op in REQ
    recognized=known and not conflict
    names=REQ[op] if known else set()
    need={alt.get(a,a) for a in names}
    miss=recognized and bool(need-d.keys())
    extra=known and bool(d.keys()-need-{key})
    def valid(u):
        if not known or u.keys()!=names:return False
        if op in TAPS:return all(type(v) in (float,int) and 0<=v<=1 for v in u.values())
        if op=='scroll':return u['direction'] in ('up','down','right','left')
        return all(isinstance(v,str) for v in u.values())
    def equal(u,r=.14):
        if op!=y['action'] or not valid(u):return False
        if op in TAPS:return math.hypot(u['x']-y['x'],u['y']-y['y'])<=r
        return all(v.strip().casefold()==y[k].strip().casefold() for k,v in u.items())
    legal=recognized and not miss and not extra
    u={k:d[alt.get(k,k)] for k in names if alt.get(k,k) in d}
    ok=legal and valid(u);match=ok and equal(u)
    alias={INV.get(k,k):v for k,v in d.items() if k!=key}
    unambiguous=len(alias)==len(d)-1
    old=d.keys()&MAP.keys();ren=d.keys()&INV.keys()
    undeclared=old if new else ren
    hist=fields(history)
    wrong_hist=bool(h in ('NO','ON') and undeclared & ({MAP[k] for k in hist} if not new else hist))
    metrics=dict(I=not ok,W=ok and not match,Y=match,A=recognized and op==y['action'],M=miss,E=extra,
        filtered=equal(u),cap=cap,malformed=not cap and obj is None,conflict=conflict,
        spelling=bool(undeclared),mixed=bool(old and ren),status='status' in d,unknown=obj is None,
        alias=recognized and unambiguous and equal(alias),history_key=wrong_hist,
        undeclared_old=new and bool(old),undeclared_new=not new and bool(ren),
        Y10=ok and equal(u,.10),Y20=ok and equal(u,.20))
    z={k:int(v) for k,v in metrics.items()}
    assert z['I']+z['Y']+z['W']==1 and z['Y']<=z['alias'] and z['Y']<=z['filtered']
    if cross:
        from score9 import measure,renamed
        from independent9 import assess
        from corrections9 import score
        o=key[0]
        check=renamed if new else measure
        x=check(text,o,y,cap)
        for k in 'I W Y A M Y10 Y20'.split():assert z[k]==x[k],k
        # Carry every forbidden spelling as an independent surplus sentinel.
        canon=text
        if new and obj is not None:
            mapped={INV.get(k,k):v for k,v in d.items() if k not in MAP}
            if old:
                k='_'
                while k in mapped:k+='_'
                mapped[k]=True
            canon=raw(mapped)
        a=assess(canon,o,y,not cap)
        assert all(a[k]==z[k] for k in 'I W Y A M status'.split())
        assert a['extra']==z['E'] and a['wrong']==z['conflict']
        assert score(canon,key,y,not cap)==(z['Y'],z['filtered'],z['M'],z['E'])
    return z

def tests(cross=False):
    goal=dict(action='click',x=0.,y=.5)
    def sc(t,h='ON',cap=False):return strict(t,h,goal,cap,[goal],cross)
    a='{"event":"click","px":0.14,"py":0.5}'
    assert sc(a)['Y'] and not sc(a)['Y10'] and sc(a,'OO')['I'] and sc(a,'OO')['alias']
    assert not sc(a.replace('0.14','0.140001'))['Y']
    assert sc(a,'NO')['history_key'] and sc(a,cap=True)['I']
    assert sc(a.replace('px','x'))['mixed'] and sc(a.replace('px','x'))['alias']
    for bad in [a[:-1],a+a,a.replace('0.14','NaN'),a.replace('0.14','Infinity'),a[:-1]+',"px":0}',a[:-1]+',"x":0}',a.replace('click','z'),a.replace('0.14','true'),a.replace(',"py":0.5',''),a[:-1]+',"action":"click"}']:
        z=sc(bad);assert z['I'] and not z['alias']
    for h in P3:
        assert strict('{"event":"home"}',h,dict(action='home'),cross=cross)['Y']
        s='x and px "status" \\ {"app_name":"abc"}'
        obj={'event':'type',('content' if h.endswith('N') else 'text'):s}
        v=strict(raw(obj),h,dict(action='type',text=s),cross=cross)
        assert v['Y'] and not v['status']
    try:translate(dict(x=1,px=2),MAP)
    except ValueError:pass
    else:raise AssertionError
    assert item(dict(action='click',x=0.,y=.5),'OUT').endswith(LINE)
if __name__=='__main__':tests()
