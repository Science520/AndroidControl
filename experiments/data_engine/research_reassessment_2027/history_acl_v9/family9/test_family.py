from controller import *
from job import run as worker
from collections import Counter
assert len(ORDER)==4 and not BUDGET.exists()
assert allocation()==read(V/'private/allocation.json')
tr=read(DIR/'train')
assert sum(x is not None for x in tr)==3999
for seed in range(5116,5122):
    frozen=read(DIR/f'{seed}.plan')
    assert len(frozen['rows'])==len(frozen['parent'])==6000
    for j in range(0,6000,4):
        batch=frozen['rows'][j:j+4]
        assert sum(int(x[-1])for x in batch)==2
        assert {x[1] for x in batch}=={'aa','ak','ka','kk'}
    for j,row in enumerate(frozen['rows'][:100]):
        for smol in (False,True):
            assert len({item(tr,j,row,c,seed,smol)[1] for c in ARMS})==1
    assert not any('target' in x for x in read(DIR/'rep'))
for x in read(DIR/'dev'):
    assert 'target' not in x
    for c in PILOT:
        prompt(x,c,True)
assert all(ORDER.count(k)==1 for k in MODELS)
assert can([task(k,'pilot',5124,2e-4) for k in ORDER],5700)
y=read(V.parent/'history_format_v2/private/C.gold')
d=[]
for x in read(DIR/'dev'):
    gold=y[x['source_id']]
    for c in PILOT:
        o=prompt(x,c,True)[1]
        label=T.dumps(rename(Frame.fit(x['size']).encode(gold),o))
        raw,pad=invert(label,x,True)
        assert not pad
        z=measure(raw,o,gold,False)
        assert z['Y'] and assess(raw,o,gold,True)['Y']
        d.append(dict(cell=c,click=int(gold['action']=='click'),**z))
a=gate(pd.DataFrame(d))
assert a['agreement'] and a['field']=='uninformative'
print('Verified six paired schedules and all 1600 synthetic self-agreement checks.')
