"""Fixed batch structure and phase order. Logical rows are distinct from inputs."""
from study import *
from formats import P2,P3
def plans(m,data,stage):
    res=[]
    for panel in (['smoke'] if stage=='smoke' else ['A','B']):
        xs=data[panel]
        for block,cells in [(2,P2),(3,P3)]:
            if block==2 and panel=='A' and m=='q':continue
            for tap in ([True,False] if block==2 else [None]):
                ids=[i for i,x in enumerate(xs) if tap is None or x['tap']==tap]
                modes=cells[:4] if tap is False else cells
                for j in range(0,len(ids),8):
                    group=ids[j:j+8]
                    width=max(len(xs[i]['inputs'][h]['ids']) for i in group for h in modes)
                    assert width+96<=2048
                    res.append(dict(panel=panel,block=block,ix=group,cells=modes,width=width))
    return res
def schedule(s,plan,smoke=False):
    j=s-5116
    for a in ('SZS' if smoke else 'SZ' if j%2==0 else 'ZS'):
        for n,b in enumerate(plan):
            modes=b['cells'];k=j%len(modes)
            order=modes[k:]+modes[:k]
            for h in (order[::-1] if j//2%2 else order):yield a,n,h

def expected(m,s,plan,stage):
    # Last smoke S is a separate technical repeat.
    for j,(a,n,h) in enumerate(schedule(s,plan,stage=='smoke')):
        yield f'{m}{s}-{j:05d}',a,n,h
