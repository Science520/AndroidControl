"""Descriptive cross-check on previously saved validation outputs, outside Stage A."""
import sys,json,gzip,collections
from pathlib import Path
import numpy as np
p=Path(__file__).resolve().parent
rr=p.parents[1]
rows=[json.loads(l) for l in open(rr/'lora/data/eval_validation.jsonl')]
def norm(s):return ' '.join(s.casefold().split())
lookup={(r['episode_id'],r['step_id'],r['screenshot_sha256']):r for r in rows}
for l in gzip.open(p.parent/'accessibility_tree/screen_text.jsonl.gz','rt'):
 e,j,h,text=json.loads(l)
 if (e,j,h) in lookup:lookup[e,j,h]['ax']=norm(text)
assert all('ax' in r for r in rows)
rng=np.random.default_rng(2027)
for cond,fields in [('screen',[]),('goal_history',['goal','history']),('step',['step_instruction']),('mix50',['step_instruction']),('lowlevel',['goal','history','step_instruction'])]:
 scores=collections.defaultdict(list)
 for seed in range(20261125,20261128):
  root=rr/('stage3/dose_response' if cond in ['mix50','lowlevel'] else 'lora')
  preds={r['source_id']:r for r in map(json.loads,open(root/'runs'/f'{cond}_seed{seed}'/'predictions_validation.jsonl'))}
  output=[]
  for r in rows:
   if r['target']['action']!='type':continue
   x=preds[r['source_id']];a=x.get('parsed') or {}
   v=norm(a.get('text','')) if a.get('action')=='type' else ''
   prompt=norm(' '.join(json.dumps(r[k],ensure_ascii=False) for k in fields))
   correct=bool(v) and v==norm(r['target']['text'])
   row=[bool(v),correct,bool(v) and v in prompt,bool(v) and v not in prompt and v in r['ax'],correct and v in prompt,correct and v not in prompt and v in r['ax']]
   output.append(row);scores[r['episode_id']].append(row)
  print(cond,seed,len(output),np.sum(output,axis=0).tolist())
 x=np.array([np.mean(s,axis=0) for s in scores.values()])
 z=x[:,3]
 print(cond,'additional AX match rate by episode',len(z),z.mean().round(4),np.round(np.quantile(z[rng.integers(0,len(z),(10000,len(z)))].mean(1),[.025,.975]),4))
