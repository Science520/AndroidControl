"""Exploratory follow-up to pilot transitions. No changes to the registered endpoints."""
import sys
import numpy as np
from supplement import verified,outcomes,Paired,j,n,save
def measure(phase):
    assert phase in ('pilot','confirm')
    v,raw=verified(phase)
    a,b=('R','U') if phase=='pilot' else ('flag','U2')
    x,tx,_=outcomes(v,raw[a])
    y,ty,_=outcomes(v,raw[b])
    p=Paired([r['episode_id'] for r in v])
    later=np.array([r['step_id']>0 for r in v])
    target=np.array([r['target']['action']=='back' for r in v])
    # Launch precedence makes three disjoint contributions.
    launch=(tx=='open_app')|(ty=='open_app')
    back=(tx=='back')|(ty=='back')
    z=dict(before=b,after=a)
    for typ,code in [('back','back'),('launch','open_app')]:
        z[typ]=dict(before=p.estimate((ty==code).astype(int),later),after=p.estimate((tx==code).astype(int),later),
            change=p.estimate((tx==code).astype(int)-(ty==code).astype(int),later))
    for k,mask in [('launch_pairs',launch),('nonlaunch_back_pairs',back&~launch),('remainder',~(back|launch))]:
        z[k]=dict(net=p.estimate((x-y)*mask,later),gains=int(((x>y)&mask&later).sum()),losses=int(((y>x)&mask&later).sum()))
    assert sum(z[k]['net']['sum'] for k in ['launch_pairs','nonlaunch_back_pairs','remainder'])==int((x-y)[:,later].sum())
    z['gold_back_agreement_delta']=p.estimate(x-y,target&later)
    save(n/(phase+'_back.json'),z)
    print(phase,[(k,z[k]['net']['sum']) for k in ('launch_pairs','nonlaunch_back_pairs','remainder')],z['back']['change'],flush=True)
if __name__=='__main__':measure(sys.argv[1])
