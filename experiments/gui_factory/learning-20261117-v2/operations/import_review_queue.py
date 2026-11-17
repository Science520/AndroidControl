import hashlib,json,pathlib,time,requests
P=pathlib.Path(__file__).resolve().parents[1];ROOT=P.parents[2];Q=P/'annotation_queue'
def log(s):print(time.strftime('%FT%TZ',time.gmtime()),s,flush=True)
def save(n,x):(Q/n).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
k=json.loads((ROOT/'experiments/remote_a100/runtime/review/state/credentials.json').read_text())['api_key'];h={'Authorization':'Token '+k};base='http://127.0.0.1:8080'
def api(method,path,**kw):
 r=requests.request(method,base+path,headers=h,timeout=60,**kw);r.raise_for_status();return r.json()
log('Check existing service on server port8080; no restart or existing project mutation')
title='GUI Factory · AITW source conflicts · 20261117 v2';projects=api('GET','/api/projects/');projects=projects.get('results',[]) if isinstance(projects,dict) else projects;found=[p for p in projects if p['title']==title];assert len(found)<=1
project=found[0] if found else api('POST','/api/projects/',json={'title':title,'description':'Blind visual-only training-source review; no predictions or auto-approval. Existing projects untouched.','label_config':(Q/'label_config.xml').read_text(),'show_skip_button':True,'maximum_annotations':1})
pid=project['id'];assert pid>8;save('created_project.json',{'project_id':pid,'server_url':f'{base}/projects/{pid}/data/','forwarded_user_url':f'http://127.0.0.1:8081/projects/{pid}/data/','forwarding':'local8081 -> remote127.0.0.1:8080','created_at':time.strftime('%FT%TZ',time.gmtime())});log(f'New dedicated project ID={pid}')
storages=api('GET','/api/storages/localfiles/',params={'project':pid});image_root=str(ROOT/'data/media/images')
if not any(s['path']==image_root for s in storages):api('POST','/api/storages/localfiles/',json={'project':pid,'path':image_root,'title':'AITW review images · no sync','synchronizable':False,'recursive_scan':False,'use_blob_urls':True,'regex_filter':'(?!)'})
tasks=json.loads((Q/'label_studio_tasks.json').read_text())
existing=api('GET','/api/tasks/',params={'project':pid,'page_size':100});existing=existing.get('tasks',existing.get('results',[])) if isinstance(existing,dict) else existing
if not existing:save('import_receipt.json',api('POST',f'/api/projects/{pid}/import',json=tasks))
else:assert {t['data']['source_id'] for t in existing}=={t['data']['source_id'] for t in tasks},'partial import needs explicit reconciliation'
actual=api('GET','/api/tasks/',params={'project':pid,'page_size':100});actual=actual.get('tasks',actual.get('results',[])) if isinstance(actual,dict) else actual
assert len(actual)==len(tasks)
for t in actual:
 full=api('GET',f'/api/tasks/{t["id"]}/');assert not full.get('annotations') and not full.get('predictions');assert full['data'] in [t['data'] for t in tasks]
for t in tasks:
 r=requests.get(base+t['data']['image'],headers=h,timeout=60);r.raise_for_status();assert hashlib.sha256(r.content).hexdigest()==t['data']['image_sha256']
save('verification.json',{'tasks':len(actual),'task_ids':[t['id'] for t in actual],'annotations':0,'predictions':0,'image_hashes_verified':True,'existing_projects_modified':False});log(f'Imported and verified {len(actual)} blind tasks; zero annotations/predictions')
