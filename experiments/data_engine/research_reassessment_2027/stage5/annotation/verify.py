from inventory import *
import jsonschema,collections
import urllib.parse
d=get('projects/15/')
assert d['is_draft'] and not d['is_published'] and d['task_number']==60
assert not get('projects/16/')['task_number']
tasks=get('tasks?project=15&page_size=100&fields=all')['tasks']
ids={t['data']['review_id']:t for t in tasks}
assert len(ids)==60 and all(not t['annotations'] for t in tasks)
data={}
for provider in ('gpt','claude'):
 records=list(map(json.loads,(p/f'{provider}_predictions.jsonl').open()))
 data[provider]={x['review_id']:x for x in records}
 assert len(data[provider])==len(records)
 for x in records:
  jsonschema.validate(x['result'],json.loads((p/'ontology_v2.json').read_text()))
  matches=[q for q in ids[x['review_id']]['predictions'] if q['model_version']==x['model']+'-medium-'+x['prompt_sha256']]
  assert len(matches)==1 and json.loads(matches[0]['result'][0]['value']['text'][0])==x
 print(provider,'valid and imported',len(records))
schema=json.loads((p/'ontology_v2.json').read_text())
pairs=set(data['gpt'])&set(data['claude'])
diff=[]
for rid in sorted(pairs):
 a,b=[data[k][rid] for k in ('gpt','claude')]
 assert all(a[k]==b[k] for k in ['prompt_sha256','schema_sha256','image_sha256'])
 a,b=a['result'],b['result']
 def coded(r):
  return dict(local=r['next_action']['locally_justified'],unique=r['next_action']['unique'],goal=r['goal_complete'],**r['preconditions'],**{k:r['consequences'][k] for k in ('effect','authorized','reversible')},sources=sorted((x['source'],x['status']) for x in r['arguments']),states=sorted(x['status'] for x in r['current_state']),requirements=sorted((x['status'],x['met']) for x in r['goal_requirements']))
 x,y=coded(a),coded(b)
 differences={k:[x[k],y[k]] for k in x if x[k]!=y[k]}
 if a['next_action']['proposal']!=b['next_action']['proposal']:differences['proposal_text_differs']=True
 if differences:diff.append(dict(id=rid,differences=differences,decision=None))
print('pairs',len(pairs),'flagged',len(diff))
if pairs:(p/f'disagreements_{len(pairs)}.jsonl').open('x').writelines(json.dumps(d)+'\n' for d in diff)
auth=json.loads((state/'credentials.json').read_text())
s.get(base+'/user/login/',timeout=15)
login=s.post(base+'/user/login/?next=/',data=dict(csrfmiddlewaretoken=s.cookies['csrftoken'],email=auth['username'],password=auth['password']),headers={'Referer':base+'/user/login/'},timeout=15)
assert '/user/login' not in login.url
for rid,t in ids.items():
 url=t['data']['image'];assert url.startswith('/data/local-files/?d=images/stage5_')
 r=s.get(base+url,timeout=25)
 assert r.status_code==200 and sha(r.content)==data['gpt'][rid]['image_sha256'],r.status_code
print('60 HTTP images equal')
