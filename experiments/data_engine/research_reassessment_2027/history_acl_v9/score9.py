from score4 import *
def measure(text,o,y,cap):
    try:v=json.loads(text,object_pairs_hook=unique,parse_constant=invalid)
    except (ValueError,RecursionError):v=None
    k=KEYS[o]
    conflict=isinstance(v,dict) and (v.keys()&set(KEYS.values()))!={k}
    if conflict and not cap:
        t=score('{}',o,y)
    else:t=score(text,o,y,cap)
    t['decl']=v[k] if not cap and isinstance(v,dict) and not conflict and v[k] in T.TYPES else '-'
    assert t['wrong']==int(conflict and not cap)
    assert t['M']<=t['I'] and t['Y']+t['I']+t['W']==1
    # Independent flags allow both a missing and a surplus field.
    declared=v.get(k) if not cap and isinstance(v,dict) else None
    t['extra']=int(isinstance(declared,str) and declared in T.TYPES and bool(set(v)-{k}-needs.get(declared,set())))
    t['status']=int(not cap and isinstance(v,dict) and 'status' in v)
    t['wait']=int(t['decl']=='wait')
    return t
def renamed(text,o,y,cap):
    from render9 import RENAMES
    try:v=json.loads(text,object_pairs_hook=unique,parse_constant=invalid)
    except (ValueError,RecursionError):v=None
    if not isinstance(v,dict):return measure(text,o,y,cap)
    inverse={z:k for k,z in RENAMES.items()}
    # Keep undeclared original keys as surplus even when both spellings appear.
    old={k for k in v if k in RENAMES}
    mapped={inverse.get(k,k):z for k,z in v.items() if k not in old}
    if old:
        sentinel='_undeclared'
        while sentinel in mapped:sentinel+='_'
        mapped[sentinel]=True
    t=measure(T.dumps(mapped),o,y,cap)
    t.update(old_name=int(bool(old)),new_name=int(bool(v.keys()&inverse.keys())))
    return t
