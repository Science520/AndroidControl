import datetime,hashlib,importlib.util,json,os,shutil,sqlite3,sys
from pathlib import Path
from collections import Counter
import requests
from PIL import Image
O=Path(__file__).resolve().parent;ROOT=O.parents[2];BASE=O.parent;P=BASE/'prospective-grounding-20261114T153500Z';F=BASE/'prospective-form-fix-20261115';RT=BASE/'runtime/review'
def log(s):print(datetime.datetime.now(datetime.timezone.utc).isoformat(),s,flush=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(n,v):(O/n).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
for n in ['private','checkpoint','frozen','logs']:(O/n).mkdir(exist_ok=True)
os.chmod(O/'private',0o700);os.chmod(O/'checkpoint',0o700)
(O/'.gitignore').write_text('private/\ncheckpoint/\n*.log\n__pycache__/\n')
log('Stage 1 verify frozen protocol and amendment hashes')
verified=[]
for d in [P,F]:
 m=json.loads((d/'artifact_manifest.json').read_text())
 for v in m['files']:assert sha(d/v['path'])==v['sha256'],str(d/v['path'])
 verified.append({'directory':str(d),'files':len(m['files'])})
prior=json.loads((P/'historical_hashes_before.json').read_text())
for p,h in prior.items():assert sha(ROOT/p)==h,p
save('preservation_before.json',{'historical':prior,'preparation_verified':verified})
for src,name in [(P/'prospective_grounding_protocol.md','prospective_grounding_protocol.md'),(F/'AMENDMENT.md','annotation_form_amendment.md'),(F/'clickable_region_schema.json','clickable_region_schema.json'),(P/'candidate_manifest.json','candidate_manifest.json')]:shutil.copyfile(src,O/'frozen'/name)
for src in (P/'frozen').iterdir():
 if src.is_file():shutil.copyfile(src,O/'frozen'/src.name)
log('Stage 2 snapshot Label Studio database and export submitted project 8 tasks')
db=RT/'state/label-studio/label_studio.sqlite3';con=sqlite3.connect(f'file:{db}?mode=ro',uri=True)
assert con.execute('pragma quick_check').fetchone()[0]=='ok'
def fingerprints():
 out={}
 for table in ['project','task','task_completion','tasks_annotationdraft','prediction']:
  rows=con.execute(f'select * from {table} order by id').fetchall();out[table]={'rows':len(rows),'sha256':hashlib.sha256(repr(rows).encode()).hexdigest()}
 return out
before=fingerprints();save('database_before.json',before)
backup=O/'private/label_studio.sqlite3';assert not backup.exists();dest=sqlite3.connect(backup);con.backup(dest);assert dest.execute('pragma integrity_check').fetchone()[0]=='ok';dest.close();os.chmod(backup,0o600)
s=requests.Session();key=json.loads((RT/'state/credentials.json').read_text())['api_key'];s.headers['Authorization']='Token '+key;url='http://127.0.0.1:8080'
if '.' in key:
 rr=s.post(url+'/api/token/refresh',json={'refresh':key},timeout=30);rr.raise_for_status();s.headers['Authorization']='Bearer '+rr.json()['access']
def get(path):
 rr=s.get(url+path,timeout=60);rr.raise_for_status();return rr.json()
project=get('/api/projects/8/');assert project['label_config']==(F/'label_config.xml').read_text()
listing=get('/api/tasks/?project=8&page_size=100');listing=listing if isinstance(listing,list) else listing['tasks'];tasks=[get(f'/api/tasks/{r["id"]}/') for r in listing]
save('checkpoint/submitted_tasks.json',tasks);save('checkpoint/project.json',project)
# Save reviewer identities only in the private checkpoint.
users=get('/api/users/');save('checkpoint/reviewer_directory.json',users)
manifest=json.loads((P/'candidate_manifest.json').read_text());expected={e['example_id']:e for e in manifest['examples']}
spec=importlib.util.spec_from_file_location('review_v11',F/'validate_review.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
log('Stage 3 per-task image/instruction, human submission, geometry and evidence validation')
checks=[];records=[]
for t in tasks:
 tid=t['id'];d=t['data'];e=expected[d['example_id']];errors=[];record=None
 try:
  assert not t.get('predictions'),'predictions already present'
  assert d['instruction']==e['instruction'],'instruction changed'
  assert hashlib.sha256(d['instruction'].encode()).hexdigest()==e['instruction_sha256'],'instruction hash'
  rr=s.get(url+d['image'],timeout=60);rr.raise_for_status();assert hashlib.sha256(rr.content).hexdigest()==e['image_sha256'],'served image hash'
  assert sha(P/e['image'])==e['image_sha256'],'source image hash'
  with Image.open(P/e['image']) as im:assert list(im.size)==e['original_size'],'image dimensions'
  for a in t.get('annotations',[]):
   for timestamp in ['created_at','updated_at']:datetime.datetime.fromisoformat(a[timestamp].replace('Z','+00:00'))
  record=v.convert_task(t,e);records.append(record)
 except Exception as ex:errors.append(str(ex))
 native=[]
 for a in t.get('annotations',[]):
  choices={r['from_name']:r.get('value') for r in a.get('result',[]) if r.get('from_name') in ['region_status','functional_coverage','decision','contrast','notes']}
  rects=[r for r in a.get('result',[]) if r.get('type')=='rectanglelabels']
  native.append({'annotation_id':a['id'],'reviewer':a.get('completed_by'),'created_at':a.get('created_at'),'updated_at':a.get('updated_at'),'cancelled':a.get('was_cancelled'),'choices':choices,'rectangles':rects})
 row={'task_id':tid,'example_id':e['example_id'],'episode_id':e['episode_id'],'application_package':e['application_package'],'instruction':e['instruction'],'errors':errors,'valid':not errors,'annotations':native,'draft_count':len(t.get('drafts',[])),'url':f'http://127.0.0.1:8081/projects/8/data?task={tid}'};checks.append(row)
 log(f'Task {tid}: '+('PASS' if not errors else 'FAIL '+str(errors)))
save('checkpoint/task_validation_details.json',checks);save('checkpoint/normalized_valid_annotations.json',records)
summary=None;gate_error=None
try:summary=v.validate_export(tasks,manifest)
except Exception as ex:gate_error=str(ex)
if summary:save('checkpoint/validated_export.json',summary)
approved=[r for r in records if r['decision']=='approved'];approved_sources=[expected[r['example_id']] for r in approved]
episodes=Counter(r['episode_id'] for r in approved_sources);apps=Counter(r['application_package'] for r in approved_sources);contrasts=Counter(r['contrast'] for r in approved)
result={'project_id':8,'tasks':len(tasks),'submitted_tasks':sum(bool(t.get('annotations')) for t in tasks),'valid_tasks':sum(r['valid'] for r in checks),'invalid_tasks':[{'task_id':r['task_id'],'errors':r['errors']} for r in checks if r['errors']],'approved_valid':len(approved),'episode_counts':dict(episodes),'application_counts':dict(apps),'contrast_counts':dict(contrasts),'functional_complete':sum(r['functional_coverage']=='complete' for r in approved),'functional_partial':sum(r['functional_coverage']=='partial' for r in approved),'duplicate_screenshots':len(approved_sources)-len({r['image_sha256'] for r in approved_sources}),'repeated_episodes':{k:n for k,n in episodes.items() if n>1},'review_gate_error':gate_error,'coverage_gate_passed':bool(summary and summary['coverage_gate_passed']),'phase1_structural_gate_passed':bool(summary),'inference_started':False,'semantic_visual_audit':'pending','all_tasks_exactly_expected':len(tasks)==20 and {t['data']['example_id'] for t in tasks}==set(expected)}
save('annotation_qa.json',result)
log('Stage 4 seal immutable development checkpoint; invalid submissions remain invalid')
cpfiles=[{'path':str(p.relative_to(O/'checkpoint')),'sha256':sha(p)} for p in sorted((O/'checkpoint').iterdir()) if p.is_file()]
cp={'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'kind':'submitted-development-snapshot','structurally_eligible':result['phase1_structural_gate_passed'],'coverage_gate_passed':result['coverage_gate_passed'],'files':cpfiles};cp['checkpoint_id']=hashlib.sha256(json.dumps(cp,sort_keys=True).encode()).hexdigest();save('checkpoint/checkpoint_manifest.json',cp)
for p in (O/'checkpoint').iterdir():os.chmod(p,0o400)
after=fingerprints();save('database_preservation.json',{'before':before,'after':after,'unchanged':before==after});assert before==after
for p,h in prior.items():assert sha(ROOT/p)==h,p
log('Complete: '+json.dumps(result))
