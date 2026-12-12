"""A role permutation diagnostic. The actor supplies a draft, not a gold target."""
import json,collections,random,hashlib,re
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
base=Path(__file__).resolve().parents[1]/'stage_a_v2'
rows=list(map(json.loads,(base/'cases.jsonl').open()))
cases=[];rng=random.Random(2027)
def permit(goal,draft):
 fields=dict(re.findall(r'^(Requested|Example) = (.+)$',goal,re.M))
 return fields.get('Requested')==draft
for i,(r,s) in enumerate(zip(rows[:600:2],rows[1:600:2])):
 assert r['key']==s['key'] and s['variant']=='swap'
 a=r['history'][-1]['text'].strip()
 # Recover donor from swap only for constructing the fixture. Never feed the answer key into permit.
 k=json.loads((base/'key.jsonl').read_text().splitlines()[i]);assert k['key']==r['key']
 b=k['donor']
 assert '\n' not in a+b and a!=b
 labels=["Requested","Example"]
 if rng.random()<.5:labels.reverse()
 for control in [True,False]:
  pairs=[]
  for true in [True,False]:
   values={'Requested':a if true else b,'Example':b if true else a}
   goal='\n'.join(x+' = '+values[x] for x in labels)
   if control:goal='\n'.join(reversed(goal.splitlines()))
   pairs.append(goal)
   assert permit(goal,a)==true
   cases.append(dict(key=r['key'],draft=a,goal=goal,reorder=control,expected=true))
  assert collections.Counter(pairs[0])==collections.Counter(pairs[1])
print('synthetic paired frames',len(cases))
with open('role_balanced.jsonl','w') as out:
 for r in cases:print(json.dumps(r),file=out)
y=np.array([x['expected'] for x in cases]);g=[r['key'] for r in cases]
X=np.array([r['goal']+'\nDraft = '+r['draft'] for r in cases])
for name,features in [('unigram',dict()),('char',dict(analyzer='char',ngram_range=(2,4),min_df=3))]:
 pred=np.zeros(len(y),bool)
 for tr,te in GroupKFold(5).split(X,y,g):
  m=make_pipeline(CountVectorizer(**features),LogisticRegression(max_iter=500))
  m.fit(X[tr],y[tr]);pred[te]=m.predict(X[te])
 print(name,'accuracy',np.mean(y==pred),'consistent paired decisions',np.mean((pred==y).reshape(-1,4).all(1)))
for name,fn in [('goal membership',lambda g,d:d in g),('first field',lambda g,d:g.splitlines()[0].split(' = ',1)[1]==d),('role',permit)]:
 pred=np.array([fn(r['goal'],r['draft']) for r in cases])
 print(name,'accuracy',np.mean(y==pred),'all four correct',np.mean((pred==y).reshape(-1,4).all(1)))
