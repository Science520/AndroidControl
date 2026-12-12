from pathlib import Path
import collections,json,hashlib,sys,re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p.parents[1]/'stage3/dose_response'))
import ctx_common as C
manifest=json.load((p/'manifest.json').open())
for k,d in manifest['files'].items():assert hashlib.sha256((p/(k+'.jsonl')).read_bytes()).hexdigest()==d
key={r['key']:r for r in map(json.loads,(p/'key.jsonl').open())}
assert len({r['episode'] for r in key.values()})==len(key)==600
pilot={t['episode'] for t in json.load((p.parent/'annotation/pilot.json').open())}
assert not pilot.intersection(r['episode'] for r in key.values())
cases=collections.defaultdict(list)
for r in map(json.loads,(p/'cases.jsonl').open()):cases[r['key']].append(r)
assert cases.keys()==key.keys()
def render(r,cell):
 fields,_,build=C.CELLS[cell]
 return build({k:r[k] for k in fields},None)
def norm(v):return ' '.join(v.casefold().split())
def bound(v,t):return bool(re.search(r'(?<!\w)'+re.escape(norm(v))+r'(?!\w)',norm(t)))
for k,rs in cases.items():
 a=key[k];v=a['value'];typecase=a['group']=='T1'
 assert [r['variant'] for r in rs]==(['intact','removed','control'] if typecase else ['intact','swap'])
 assert len({json.dumps([r[x] for x in ('history','screenshot','screenshot_sha256')]) for r in rs})==1
 assert bound(v,rs[0]['goal'])
 if typecase:
  assert a['target']['text'].strip()==v and not bound(v,render(rs[1],'I4'))
  assert all(bound(v,render(rs[2],cell)) for cell in ('I2','I3','I4'))
 else:
  assert rs[0]['history'][-1]['text'].strip()==v and bound(a['donor'],rs[1]['goal']) and not bound(v,rs[1]['goal'])
 for cell in ['I0','I2','I3','I4']:
  assert len(set(render(r,cell) for r in rs))==(1 if cell=='I0' or cell=='I3' and not typecase else len(rs))
print('600 paired sets, text, visibility and identity checks passed',flush=True)
rng=np.random.default_rng(2027)
def ci(z):
 z=np.array(z)
 return np.round([z.mean(),*np.quantile(z[rng.integers(0,len(z),(10000,len(z)))].mean(1),[.025,.975])],4).tolist()
for group in ['T1','T2']:
 pairs=[rs for k,rs in cases.items() if key[k]['group']==group]
 # Includes the control as supported. Predict edit condition only, no reference value in features.
 data=[r for rs in pairs for r in rs]
 y=np.array([r['variant'] in ('removed','swap') for r in data])
 groups=[r['key'] for r in data]
 for cell in ['I2','I3','I4']:
  X=np.array([re.sub(r"[^a-z0-9]+"," ",render(r,cell).lower()).strip() for r in data]);pred=np.zeros(len(y),bool)
  for train,test in GroupKFold(5).split(X,y,groups):
   model=make_pipeline(TfidfVectorizer(analyzer='char',ngram_range=(2,4),min_df=3),LogisticRegression(class_weight='balanced',max_iter=300))
   model.fit(X[train],y[train]);pred[test]=model.predict(X[test])
  z=pred.reshape(300,-1).astype(int)
  print(group,cell,'edited minus intact rejection',ci(z[:,1]-z[:,0]),'rejection by variant',z.mean(0).round(4),flush=True)
 if group=='T2':
  scores=[]
  for r0,r1 in pairs:
   v=r0['history'][-1]['text'].strip()
   scores.append([bound(v,render(r1,'I2')),bound(v,r1['goal']),bound(v,r1['goal']) and bound(v,r0['history'][-1]['text'])])
  a=np.array(scores,int)
  print('T2 any, goal, role acceptance on swaps',a.mean(0),'paired uplift vs goal',ci(a[:,1]-a[:,2]),flush=True)
