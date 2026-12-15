from pathlib import Path as P
import hashlib,json,collections
import numpy as np
p=P(__file__).resolve().parent;r=p.parent;root=r.parents[2]
inputs={}
def rows(f):
 b=f.read_bytes();inputs[str(f.relative_to(root))]=hashlib.sha256(b).hexdigest();return list(map(json.loads,b.splitlines()))
v=rows(r/'lora/data/eval_validation.jsonl');eps=np.array([x['episode_id'] for x in v])
def get(cell):
 y=[]
 for i in range(20261125,20261128):
  folder='goal_history_seed'+str(i)
  f=(r/'lora/runs'/folder/'predictions_validation.jsonl' if cell=='I2' else r/'cross_condition/predictions'/folder/cell/'validation.jsonl')
  a=rows(f);assert [x['source_id'] for x in a]==[x['source_id'] for x in v]
  y.append([x['step_correct'] for x in a])
 return np.array(y,dtype=float)
full,goal,hist,empty=map(get,['I2','I1_Bm','IH_Bm','I0_Bm'])
typed=np.array([any(z['action']=='type' for z in x['history']) for x in v])
recent=np.array([bool(x['history']) and x['history'][-1]['action']=='type' for x in v])
def calc(z,mask):
 ep,idx=np.unique(eps[mask],return_inverse=True)
 d=z[:,mask].mean(0)
 w=np.random.default_rng(20261215).multinomial(len(ep),np.ones(len(ep))/len(ep),size=10000)
 b=(w@np.bincount(idx,d))/(w@np.bincount(idx))
 return np.round(100*np.r_[d.mean(),np.quantile(b,[.025,.975])],2)
short=get('I1')
for name,mask in [('all',np.ones(len(v),bool)),('history',np.array([bool(x['history']) for x in v])),('typed',typed),('recent',recent),('other',~typed)]:
 print(name,mask.sum(),len(set(eps[mask])),np.round([x[:,mask].mean()*100 for x in [full,goal,hist,empty]],2),'delete',calc(full-short,mask),'history effect',calc(full-goal,mask),'interaction',calc(full-goal-hist+empty,mask),'seed changes',np.sum((full-goal)[:,mask],1))
(p/'history_inputs.json').write_text(json.dumps(inputs,indent=1))
