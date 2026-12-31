"""Structure-aware transformations. No user or value string replacements."""
import json
P2='R Q4 IN OUT TJ TP'.split()
P3='OO NO ON NN empty-O empty-N'.split()
MAP=dict(x='px',y='py',direction='dir',text='content',app_name='app')
INV={v:k for k,v in MAP.items()}
TAPS=['click','long_press']
LINE='\n   {"status":"ok"}'
def raw(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def translate(a,mapping):
    if set(a)&set(mapping.values()):raise ValueError('reserved spelling')
    return {mapping.get(k,k):v for k,v in a.items()}
def fields(items):return set().union(*(a.keys() for a in items))&MAP.keys()
def tap(x):return any(a['action'] in TAPS for a in x['history'])
def item(a,h):
    k=a['action']
    if h in P3:
        v={('event' if key=='action' else key):value for key,value in a.items()}
        if h.startswith('N'):
            z=translate(v,MAP)
            assert raw(translate(z,INV))==raw(v)
            return raw(z)
        return raw(v)
    if h=='IN':return raw(dict(a,status='ok'))
    if h=='OUT':return raw(a)+LINE
    if h=='Q4' or h=='TJ' and k in TAPS:return raw(dict(action=k))
    if h=='TP' and k in TAPS:return k
    return raw(a)
def prompts(x):
    from render9 import eval9,render,SYSTEM,system9,RENAMES
    assert MAP==RENAMES
    out={}
    for h in (P2 if tap(x) else P2[:4])+P3:
        op='e' if h in P3 else 'a'
        sys=system9(SYSTEM) if h.endswith('N') and h in P3 else SYSTEM
        text=render(x,'D-eb' if h.startswith('empty') else 'H'+op+op+'b')
        if not h.startswith('empty'):
            head,body=text.rsplit('\nPrevious actions:\n',1)
            original,tail=body.rsplit('\nChoose the next action.',1)
            def records(c):return '\n'.join(f'{j+1}. '+item(a,c) for j,a in enumerate(x['history']))
            assert original==records('OO' if op=='e' else 'R')
            body=records(h)
            if h=='OUT':
                assert body.replace(LINE,'')==original and body.replace('}'+LINE,',"status":"ok"}')==records('IN')
            text=head+'\nPrevious actions:\n'+body+'\nChoose the next action.'+tail
        ref=dict(Q4='Q4',IN='Q7',OO='Q1',ON='C1',**{'empty-O':'D','empty-N':'C2'}).get(h)
        if ref:assert sys+'\n'+text==eval9(x,ref,SYSTEM+'\nV4_PLACEHOLDER')
        out[h]=(sys,text)
    return out
