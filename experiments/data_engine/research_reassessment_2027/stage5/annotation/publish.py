from inventory import *
from urllib.parse import quote
pilot=json.loads((p/'pilot.json').read_text())
tasks=[]
for t in pilot:
 rid=t['context']['review_id']
 img=root/t['image']['path']
 data=img.read_bytes()
 assert sha(data)==t['image']['sha256']
 rel='images/stage5_'+rid+'.png'
 dest=root/'data/media'/rel
 if not dest.exists():dest.open('xb').write(data)
 assert sha(dest.read_bytes())==sha(data)
 tasks.append(dict(data=dict(review_id=rid,image='/data/local-files/?d='+rel,context=json.dumps(t['context'],ensure_ascii=False))))
title='Stage 5 · AI predictions only · ontology 2.0'
config='<View><Header value="AI results only. No human annotation."/><Image name="screen" value="$image"/><Text name="context" value="$context"/><TextArea name="assessment" toName="screen" editable="false" rows="16"/></View>'
def post(path,data):
 r=s.post(base+'/api/'+path,json=data,timeout=60)
 if not r.ok:print(r.status_code,r.text[:350])
 r.raise_for_status();return r.json()
receipt=p/'project.json'
projects=get('projects?page_size=100')['results']
assert receipt.exists(), 'Never retry project creation'
pid=json.loads(receipt.read_text())['id']
assert pid>14
detail=get(f'projects/{pid}/')
assert detail['title']==title and detail['label_config']==config and not detail['is_published']
if not detail['task_number']:print(post(f'projects/{pid}/import',tasks))
actual=get(f'tasks?project={pid}&page_size=100&fields=all')['tasks']
assert len(actual)==60
assert {t['data']['review_id']:t['data'] for t in actual}=={t['data']['review_id']:t['data'] for t in tasks}
assert all(not t['annotations'] for t in actual)
print(base+f'/projects/{pid}/data/',len(actual),'draft',get(f'projects/{pid}/')['is_draft'])
