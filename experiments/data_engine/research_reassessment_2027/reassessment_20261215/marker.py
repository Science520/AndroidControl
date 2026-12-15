"""Paired contrast of two absence formats. Refuse drift in historical predictions."""
from pathlib import Path
import json,hashlib,numpy as np
d=Path(__file__).resolve().parent
root=d.parents[3]
inventory=json.loads((d/'history_inputs.json').read_text())
def rows(path):
    data=path.read_bytes()
    assert hashlib.sha256(data).hexdigest()==inventory[str(path.relative_to(root))]
    return [json.loads(x) for x in data.splitlines()]
val=rows(d.parent/'lora/data/eval_validation.jsonl')
def read(cell):
    m=[]
    for seed in range(20261125,20261128):
        z=rows(d.parent/'cross_condition/predictions'/f'goal_history_seed{seed}'/cell/'validation.jsonl')
        assert [x['source_id'] for x in val]==[x['source_id'] for x in z]
        m.append([x['step_correct'] for x in z])
    return np.array(m,float)
delta=read('I1')-read('I1_Bm')
for name,mask in [('all',np.ones(len(val),bool)),('first',np.array([not z['history'] for z in val])),('nonfirst',np.array([bool(z['history']) for z in val])),('post_type',np.array([bool(z['history']) and z['history'][-1]['action']=='type' for z in val]))]:
    ep,idx=np.unique(np.array([x['episode_id'] for x in val])[mask],return_inverse=True)
    w=np.random.default_rng(20261215).multinomial(len(ep),np.ones(len(ep))/len(ep),size=10000)
    z=delta[:,mask].mean(0)
    draws=(w@np.bincount(idx,z))/(w@np.bincount(idx))
    print(name,len(z),len(ep),'deleted minus marked',np.round(100*np.r_[z.mean(),np.quantile(draws,[.025,.975])],2),'seeds',np.round(100*delta[:,mask].mean(1),2))
ep,idx=np.unique(np.array([x['episode_id'] for x in val]),return_inverse=True)
first=np.array([not z['history'] for z in val])
assert np.all(np.bincount(idx,first.astype(int))==1)
assert all(int(x['source_id'].split(':')[-1])==0 for x in val if not x['history'])
w=np.random.default_rng(20261215).multinomial(len(ep),np.ones(len(ep))/len(ep),size=10000)
def paired(mask):
    z=delta[:,mask].mean(0)
    return z.mean(),(w@np.bincount(idx[mask],z,minlength=len(ep)))/(w@np.bincount(idx[mask],minlength=len(ep)))
a,b=paired(first)
c,e=paired(~first)
print('phase interaction pp',np.round(100*np.r_[c-a,np.quantile(e-b,[.025,.975])],2))
