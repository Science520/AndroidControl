from common4 import *
import numpy as np,csv
from safetensors.numpy import load_file
prior=W.parent/'history_acl_v5/private'
def records_of(family):
    for path in sorted(prior.glob(family+'fit*-1/launch.json')):
        d=path.parent
        assert read(d/'audit.json')['success']
        for j,t in read(path)['tasks'].items():
            if t['n']!=15996 or t['base']!=family:continue
            yield (t['seed'],t['c']),d/j
def distance(x,y):
    a,b=[load_file(p/'1500/adapter_model.safetensors') for p in [x,y]]
    assert set(a)==set(b)
    same=all(np.array_equal(a[k],b[k]) for k in a)
    num=den=0.
    for k in sorted(a):
        if 'lora_A' not in k:continue
        u,v=[m[k.replace('lora_A','lora_B')].astype(float)@m[k].astype(float) for m in [a,b]]
        num+=np.square(u-v).sum();den+=(np.square(u).sum()+np.square(v).sum())/2
    return same,float((num/den)**.5)
if __name__=='__main__':
    import torch
    dest=[]
    for family in 'sq':
        tab=dict(records_of(family))
        for s in sorted({k[0] for k in tab}):
            x,y=tab[s,'fixed'],tab[s,'all_four']
            plan=read(prior/f'{s}.plans')
            assert plan['fixed'][:6000]==plan['all_four'][:6000]
            same,dist=distance(x,y)
            if family=='s' and s<=5105:
                cp=x/'1500'
                assert all(digest(cp/k)==h for k,h in read(cp/'manifest.json').items())
                a=torch.load(cp/'state.pt',weights_only=False,map_location='cpu')
                assert a['index']==6000 and a['step']==a['scheduler']['last_epoch']==1500 and a['sampler']==sha(dump(plan['fixed']))
            dest.append([family,s,int(same),dist]);log(*dest[-1])
    with (W/'drift.csv').open('w') as f:csv.writer(f).writerows([['family','seed','identical','relative_product_distance']]+dest)
