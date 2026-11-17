import datetime,hashlib,json,os,sqlite3
from pathlib import Path
import requests
O=Path(__file__).resolve().parent;P=O.parent/'prospective-grounding-20261114T153500Z';ROOT=O.parents[2];BASE=O.parent/'runtime/review';URL='http://127.0.0.1:8080'
def log(x):print(datetime.datetime.now(datetime.timezone.utc).isoformat(),x,flush=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
assert not (O/'applied.json').exists(),'Already applied; inspect receipt'
(O/'private').mkdir(exist_ok=True);os.chmod(O/'private',0o700);(O/'.gitignore').write_text('private/\n*.log\n__pycache__/\n')
log('Stage 1: verify frozen preparation and snapshot current annotation state')
manifest=json.loads((P/'artifact_manifest.json').read_text())
for f in manifest['files']:assert sha(P/f['path'])==f['sha256'],f['path']
con=sqlite3.connect(f'file:{BASE}/state/label-studio/label_studio.sqlite3?mode=ro',uri=True)
assert con.execute('select count(*) from prediction where task_id in (select id from task where project_id=8)').fetchone()[0]==0,'Prospective predictions already exist; cannot silently amend protocol'
def fingerprint():
 out={}
 for table,where in [('task','1=1'),('task_completion','1=1'),('tasks_annotationdraft','1=1'),('prediction','1=1'),('project','id<>8')]:
  rows=con.execute(f'select * from {table} where {where} order by id').fetchall();out[table]={'count':len(rows),'sha256':hashlib.sha256(repr(rows).encode()).hexdigest()}
 return out
before=fingerprint();backup=O/'private/before.sqlite3';assert not backup.exists();dest=sqlite3.connect(backup);con.backup(dest);assert dest.execute('pragma integrity_check').fetchone()[0]=='ok';dest.close();os.chmod(backup,0o600)
s=requests.Session();key=json.loads((BASE/'state/credentials.json').read_text())['api_key'];s.headers['Authorization']='Token '+key
if '.' in key:
 r=s.post(URL+'/api/token/refresh',json={'refresh':key},timeout=30);r.raise_for_status();s.headers['Authorization']='Bearer '+r.json()['access']
def api(method,path,**kw):
 r=s.request(method,URL+path,timeout=30,**kw)
 if r.status_code>=400:
  save('api_error.json',{'status':r.status_code,'details':r.json().get('validation_errors')});raise RuntimeError(f'HTTP {r.status_code}')
 return r.json()
p=api('GET','/api/projects/8/');(O/'label_config_before.xml').write_text(p['label_config'])
assert p['label_config']==(P/'human_review/label_config.xml').read_text(),'Unexpected form changes'
log('Stage 2: change only Project 8 label configuration')
config=(O/'label_config.xml').read_text();api('PATCH','/api/projects/8/',json={'label_config':config})
after_project=api('GET','/api/projects/8/');assert after_project['label_config']==config
assert after_project['parsed_label_config']['region_status']['type']=='Choices'
log('Stage 3: verify all tasks, annotations, drafts, predictions and other projects unchanged')
after=fingerprint();assert before==after,'Concurrent state change detected; inspect before/after, never overwrite human edits'
for f in manifest['files']:assert sha(P/f['path'])==f['sha256']
save('applied.json',{'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'project_id':8,'url':'http://127.0.0.1:8081/projects/8/data/','before':before,'after':after,'annotations_and_drafts_unchanged':True,'original_preparation_unchanged':True,'new_predictions':0,'backup_sha256':sha(backup),'new_config_sha256':sha(O/'label_config.xml'),'tests_passed':7,'browser_visual_tested':False})
with (ROOT/'PROJECT.md').open('a') as f:f.write('\n## '+datetime.datetime.now(datetime.timezone.utc).isoformat()+' — prospective form status fix\n- **Changed:** Project 8 now allows visually_identified and not_testable together via independent checkboxes. New versioned schema/export adapter preserves legacy single-choice records and separates explicit visual identification from action testability.\n- **Files:** experiments/remote_a100/prospective-form-fix-20261115/ contains amendment, configuration, validator, seven passing regression tests, backup and preservation receipts.\n- **Preserved:** All tasks, annotations, drafts, predictions, other project records and original preparation artifacts unchanged. No inference, GPU/Pancancer changes or threshold changes; waiting for human review.\n')
files=[{'path':str(p.relative_to(O)),'sha256':sha(p)} for p in sorted(O.rglob('*')) if p.is_file() and p.name not in ['artifact_manifest.json','apply.log']]
save('artifact_manifest.json',{'files':files,'excluded':['artifact_manifest.json','apply.log (active log)']})
log('Complete: independent status checkboxes enabled; all annotation state preserved')
