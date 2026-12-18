"""Native action-only counterfactuals if the two-binding gate closes."""
from common4 import *
from bind import proc_load
tok=proc_load(False).tokenizer
xs=read(Q/'N.cases');meta=read(Q/'N.index')
pairs=read(Q/'pairs');b=[]
for i,(x,z) in enumerate(zip(xs,meta,strict=True)):
    frame=z['frame'].replace(SYSTEM,T.SYSTEM)
    assert frame!=z['frame']
    for cell,d in ([(c,None) for c in ['D-ab','Haab','Hkab','Taab','Tkab','D-ap','Haap','Hkap','Taap','Tkap','Haar','Haan','Taar','Taan']]+([(c,pairs[str(i)]) for c in ['Haab','Taab']] if str(i) in pairs else [])):
        t=render(x,cell,None if d is None else xs[d]).rsplit('\n',1)[0]
        if cell[-1]=='p':
            assert t.endswith('Choose the next action.')
            t=t[:-len('Choose the next action.')]+'Select the action to take next.'
        if cell[-1]=='n':t=t.replace('Read the following sentence carefully.','Read the following sentence very carefully.')
        if d is None and cell[-1]=='b':assert t==ctext(x,cell[0]+('_kind' if cell[1]=='k' else ''))
        full=frame.replace('V4_PLACEHOLDER',t)
        ids=tok.encode(full,add_special_tokens=False)
        assert len(ids)+96<2048 and tok.decode(ids,skip_special_tokens=False)==full
        if cell[-1]=='n':assert len(ids)==len(b[-1]['ids'])
        b.append(dict(folder='N',i=i,cell=cell,donor=d,sha=z['sha'],pixels=z['pixels'],grid=z['grid'],ids=ids,text=sha(full)))
assert len(b)==8504
put(Q/'native',b,True)
log('native',len(b))
