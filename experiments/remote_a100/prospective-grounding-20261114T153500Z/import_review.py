"""Create only a new project; never submit labels or run predictions."""
from pathlib import Path
import datetime,hashlib,json,os,sqlite3,requests,xml.etree.ElementTree as ET
O=Path(__file__).resolve().parent;ROOT=O.parents[2];BASE=O.parent/'runtime/review';URL='http://127.0.0.1:8080'
def log(s):print(datetime.datetime.now(datetime.timezone.utc).isoformat(),s,flush=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(n,x):(O/n).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
assert not (O/'project.json').exists(),'Import already created a project; inspect receipts before retrying'
manifest=json.loads((O/'candidate_manifest.json').read_text());examples={r['example_id']:r for r in manifest['examples']}
tasks=json.loads((O/'human_review/label_studio_tasks.json').read_text());config=(O/'human_review/label_config.xml').read_text()
ET.fromstring(config);assert len(tasks)==20
for t in tasks:
 assert set(t)=={'data'};d=t['data'];e=examples[d['example_id']]
 assert set(d)=={'example_id','image','instruction','image_sha256','instruction_sha256'}
 assert d['instruction']==e['instruction'] and sha(O/e['image'])==d['image_sha256']==e['image_sha256']
log('Stage 1: validate source-only package and authenticate existing local service')
s=requests.Session();key=json.loads((BASE/'state/credentials.json').read_text())['api_key'];s.headers['Authorization']='Token '+key
if '.' in key:
 rr=s.post(URL+'/api/token/refresh',json={'refresh':key},timeout=30);rr.raise_for_status();s.headers['Authorization']='Bearer '+rr.json()['access']
def api(method,path,**kw):
 r=s.request(method,URL+path,timeout=60,**kw)
 if r.status_code>=400:
  try:err=r.json().get('validation_errors')
  except ValueError:err=None
  save('api_error.json',{'method':method,'path':path,'status':r.status_code,'validation_errors':err});raise RuntimeError(f'HTTP {r.status_code}: {method} {path}')
 return r.json()
identity=api('GET','/api/current-user/whoami')
projects=api('GET','/api/projects/?page_size=100');existing=projects['results'] if isinstance(projects,dict) else projects
assert {p['id'] for p in existing}==set(range(1,8)),'Unexpected project inventory; inspect before mutation'
log('Stage 2: consistent SQLite backup and Projects 1–7 content fingerprints')
db=BASE/'state/label-studio/label_studio.sqlite3';con=sqlite3.connect(f'file:{db}?mode=ro',uri=True);assert con.execute('pragma quick_check').fetchone()[0]=='ok'
def fingerprint():
 out={}
 for table,condition in [('project','id<=7'),('task','project_id<=7'),('task_completion','task_id in (select id from task where project_id<=7)'),('tasks_annotationdraft','task_id in (select id from task where project_id<=7)'),('prediction','task_id in (select id from task where project_id<=7)')]:
  rows=con.execute(f'select * from {table} where {condition} order by id').fetchall();out[table]={'count':len(rows),'sha256':hashlib.sha256(repr(rows).encode()).hexdigest()}
 return out
before=fingerprint();backup=O/'private/label_studio.sqlite3';assert not backup.exists();dst=sqlite3.connect(backup);con.backup(dst);assert dst.execute('pragma integrity_check').fetchone()[0]=='ok';dst.close();os.chmod(backup,0o600)
save('backup_receipt.json',{'path':str(backup),'sha256':sha(backup),'integrity':'ok','existing_before':before})
# Pin protocol/schema/candidates/gate before project creation, with zero model outputs.
freeze={n:sha(O/n) for n in ['prospective_grounding_protocol.md','clickable_region_schema.json','candidate_manifest.json','validate_review.py','human_review/label_config.xml','human_review/REVIEW_INSTRUCTIONS.md']}
save('preregistration.json',{'registered_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sha256':freeze,'new_predictions':0,'new_annotations':0,'existing_historical_result_unchanged':True})
log('Stage 3: create prospective project and import 20 empty tasks')
p=api('POST','/api/projects/',json={'title':'AndroidControl · prospective grounding v1 (20)','description':'Independent prospective development review. No predictions or prefilled boxes. Blue=visual target; green=independently verified action region with per-region evidence. Complete all 20 decisions before any inference. See prospective_grounding_protocol.md and REVIEW_INSTRUCTIONS.md in prospective-grounding-20261114T153500Z.','label_config':config})
pid=p['id'];assert pid>7
save('project.json',{'project_id':pid,'url':f'http://127.0.0.1:8081/projects/{pid}/data/','server_url':f'http://127.0.0.1:8080/projects/{pid}/data/','created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'label_config_sha256':sha(O/'human_review/label_config.xml'),'service':'Existing ac_prepare:review_service tmux pane; not restarted','status':'awaiting_human_submissions'})
receipt=api('POST',f'/api/projects/{pid}/import?return_task_ids=true',json=tasks);save('import_receipt.json',receipt)
p=api('GET',f'/api/projects/{pid}/');assert p['label_config']==config
listing=api('GET',f'/api/tasks/?project={pid}&page_size=100');rows=listing if isinstance(listing,list) else listing['tasks'];assert len(rows)==20
mapping=[];full=[]
for row in rows:
 t=api('GET',f'/api/tasks/{row["id"]}/');full.append(t);d=t['data'];e=examples[d['example_id']]
 assert d==next(v['data'] for v in tasks if v['data']['example_id']==e['example_id'])
 assert not t.get('annotations') and not t.get('predictions') and not t.get('drafts')
 rr=s.get(URL+d['image'],timeout=60);assert rr.status_code==200 and hashlib.sha256(rr.content).hexdigest()==e['image_sha256']
 mapping.append({'task_id':t['id'],'example_id':e['example_id'],'episode_id':e['episode_id'],'application_package':e['application_package'],'instruction':e['instruction'],'image_sha256':e['image_sha256'],'url':f'http://127.0.0.1:8081/projects/{pid}/data?task={t["id"]}'})
 log(f'Verified task {t["id"]}: exact instruction/image; no labels, drafts or predictions')
save('task_source_mapping.json',mapping)
save('private/initial_task_export.json',full);os.chmod(O/'private/initial_task_export.json',0o600)
after=fingerprint();save('existing_content_verification.json',{'before':before,'after':after,'unchanged':before==after});assert before==after
assert con.execute('pragma quick_check').fetchone()[0]=='ok';con.close()
assert all(sha(O/n)==h for n,h in freeze.items())
save('import_validation.json',{'project_id':pid,'tasks':20,'exact_images_verified':20,'exact_instructions_verified':20,'annotations':0,'drafts':0,'predictions':0,'projects_1_to_7_unchanged':True,'server_label_config_exact':True,'server_parsed_config':p.get('parsed_label_config'),'browser_interaction_tested':False,'conditional_box_evidence_requirements':'Enforced by validate_review.py after full export; UI does not enforce all semantic conditions','protocol_unchanged_since_preregistration':True,'inference_run':False})
log(f'Complete: Project {pid}, 20 pending human reviews; stop before inference')
