from pathlib import Path
import json,hashlib,sqlite3,os,datetime,csv,xml.etree.ElementTree as ET,requests
ROOT=Path.cwd(); R=Path(__file__).resolve().parent; P=ROOT/'experiments/remote_a100/native-grounding-20261114T092631Z'; H=P/'human_review'; BASE=ROOT/'experiments/remote_a100/runtime/review'; url='http://127.0.0.1:8080'
def log(x):print(datetime.datetime.now(datetime.timezone.utc).isoformat(),x,flush=True)
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def save(name,obj): (R/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
s=requests.Session(); key=json.loads((BASE/'state/credentials.json').read_text())['api_key']; s.headers['Authorization']='Token '+key
if '.' in key:
    rr=s.post(url+'/api/token/refresh',json={'refresh':key},timeout=30); assert rr.status_code==200
    s.headers['Authorization']='Bearer '+rr.json()['access']
def api(method,path,**kw):
    response=s.request(method,url+path,timeout=60,**kw)
    if response.status_code>=400:
        save('api_validation_error.json',{'status':response.status_code,'validation_errors':response.json().get('validation_errors')})
        raise RuntimeError(f'{method} {path} HTTP {response.status_code}')
    return response.json()
log('Stage 1 validate source package and API identity')
api('GET','/api/current-user/whoami')
tasks=json.loads((H/'label_studio_tasks.json').read_text()); manifest=json.loads((P/'development_dataset_manifest.json').read_text()); examples={x['example_id']:x for x in manifest['examples']}; assert len(tasks)==len(examples)==10
config=(H/'label_config.xml').read_text(); xml=ET.fromstring(config); controls={x.get('name'):x for x in xml.iter() if x.get('name')}
assert controls['instruction'].get('value')=='$instruction'
assert {x.get('value') for x in controls['decision']}=={'approved','rejected','needs_context'}
assert {x.get('value') for x in controls['contrast']}=={'object','function','attribute','spatial','condition','other_or_not_applicable'}
assert controls['target'].tag=='RectangleLabels' and len(controls['target'])==1
for t in tasks:
    assert set(t)=={'data'} and set(t['data'])=={'example_id','image','instruction','image_sha256'}
    e=examples[t['data']['example_id']]; assert t['data']['instruction']==e['instruction']; assert sha(P/e['image'])==e['image_sha256']==t['data']['image_sha256']
log('Stage 2 consistent SQLite backup and existing-content fingerprints')
db=BASE/'state/label-studio/label_studio.sqlite3'; con=sqlite3.connect(f'file:{db}?mode=ro',uri=True)
assert con.execute('pragma quick_check').fetchone()[0]=='ok'
def oldfingerprints():
    result={}
    for table,condition in [('project','id<=6'),('task','project_id<=6'),('task_completion','task_id in (select id from task where project_id<=6)')]:
        rows=con.execute(f'select * from {table} where {condition} order by id').fetchall()
        result[table]={'rows':len(rows),'sha256':hashlib.sha256(repr(rows).encode()).hexdigest()}
    return result
before=oldfingerprints(); original={'path':str(db),'size':db.stat().st_size,'sha256':sha(db),'mode':oct(db.stat().st_mode & 0o777),'uid':db.stat().st_uid,'gid':db.stat().st_gid}
backup=R/'private/label_studio.sqlite3'; assert not backup.exists(); dest=sqlite3.connect(backup); con.backup(dest); assert dest.execute('pragma integrity_check').fetchone()[0]=='ok';dest.close();os.chmod(backup,db.stat().st_mode & 0o777)
assert backup.stat().st_uid==db.stat().st_uid and backup.stat().st_gid==db.stat().st_gid
save('backup_receipt.json',{'original':original,'backup_path':str(backup),'backup_sha256':sha(backup),'integrity':'ok','existing_before':before})
log('Stage 3 create new project with exact supplied schema')
assert not (R/'project.json').exists(), 'Do not rerun mutations; use saved project receipt'
existing=api('GET','/api/projects/?page_size=100')
assert not [p for p in existing['results'] if p['id']>6], 'New project exists: inspect before retry'
project=api('POST','/api/projects/',json={'title':'AndroidControl · native dev review (10)','description':'Ten nonpilot development candidates. Human review only; no prefilled targets or predictions. Draw exactly one tight target for approved examples. Reject or needs_context when unidentifiable.','label_config':config})
pid=project['id']; assert pid>6
save('project.json',{'project_id':pid,'url':f'http://127.0.0.1:8081/projects/{pid}/data/','created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_package':str(H),'label_config_sha256':sha(H/'label_config.xml')})
result=api('POST',f'/api/projects/{pid}/import?return_task_ids=true',json=tasks);save('import_receipt.json',result)
log(f'Created project {pid}; verifying imported tasks')
project=api('GET',f'/api/projects/{pid}/'); assert project['label_config']==config
listing=api('GET',f'/api/tasks/?project={pid}&page_size=100')
rows=listing if isinstance(listing,list) else listing['tasks'];assert len(rows)==10
mapping=[]; images=[]
for row in rows:
    t=api('GET',f'/api/tasks/{row["id"]}/'); data=t['data']; e=examples[data['example_id']]; original=next(x['data'] for x in tasks if x['data']['example_id']==data['example_id']); assert data==original
    assert not t.get('annotations') and not t.get('predictions') and not t.get('drafts')
    response=s.get(url+data['image'],timeout=60); assert response.status_code==200
    imagehash=hashlib.sha256(response.content).hexdigest(); assert imagehash==e['image_sha256']
    mapping.append({'task_id':t['id'],'example_id':data['example_id'],'episode_id':e['episode_id'],'instruction':data['instruction'],'image_sha256':imagehash,'task_url':f'http://127.0.0.1:8081/projects/{pid}/data?task={t["id"]}'})
    images.append({'task_id':t['id'],'http_status':200,'content_type':response.headers.get('Content-Type'),'sha256':imagehash,'matches_package':True})
    log(f'Image and exact instruction verified for task {t["id"]}')
assert len({x['example_id'] for x in mapping})==10
save('task_source_mapping.json',mapping);save('image_hash_verification.json',images)
after=oldfingerprints();save('existing_content_verification.json',{'before':before,'after':after,'unchanged':before==after});assert before==after
assert con.execute('pragma quick_check').fetchone()[0]=='ok';con.close()
save('schema_validation.json',{'project_id':pid,'source_config_exact_match':True,'server_parsed_config':project.get('parsed_label_config'),'exact_instructions_verified':10,'original_images_verified':10,'empty_annotations':10,'empty_predictions':10,'rectangle_label':'target','rectangle_limit':'Supplied schema supports rectangles but does not enforce a maximum count. Exactly one for approved tasks is a human-review and post-export validation rule.','decisions':['approved','rejected','needs_context'],'contrast_categories':['object','function','attribute','spatial','condition','other_or_not_applicable'],'identity_and_timestamps':'Native submitted annotations retain completed_by, created_at, updated_at; no submissions created for testing.','browser_visual_tested':False})
(R/'REVIEW_INSTRUCTIONS.md').write_text(f'''# Review the ten development candidates\n\nOpen http://127.0.0.1:8081/projects/{pid}/data/ with the existing remote login and VS Code forwarding local 8081 to remote 8080. The Mac local service remains on 8080.\n\n1. Open each of the ten tasks. Read the exact instruction above the original screenshot.\n2. If the target is visible and unambiguous, select target and draw exactly one tight rectangle. Choose approved. The supplied schema does not prevent extra rectangles: delete accidental extras before submitting.\n3. If unsuitable or ambiguous, choose rejected or needs_context; do not guess a target. A rectangle is not required for these decisions.\n4. Choose object, function, attribute, spatial, condition, or other_or_not_applicable. Use notes for uncertainty. Do not force a contrast category that does not apply.\n5. Click Submit for every task, using your own existing account. Do not merely leave a draft. Native Label Studio records annotator identity and submission timestamps.\n6. Confirm all ten tasks show submitted annotations. In this project's Export menu choose JSON (the full Label Studio format), then export/download. Preserve the complete annotations, completed_by, created_at and updated_at fields, not only task data or CSV.\n\nIf this Label Studio version exports through an Export snapshot dialog, create a snapshot and download its JSON format. Keep the original export unchanged. After you confirm completion, an authenticated server-side JSON export can be saved under a new timestamped run directory, without copying credentials into a shell command.\n\nReview validation will check ten submitted decisions, your identity/timestamps, unchanged image/instruction hashes, exactly one valid rectangle for each approved task, and valid contrast choices. This is a separate development review, not a repeat of Project 6. No automatic approval or inference will occur before your reviews.\n''')
(R/'REPORT.md').write_text(f'''# Development review import verified\n\nProject **{pid}**: http://127.0.0.1:8081/projects/{pid}/data/\n\nExactly ten tasks imported. Task data and instruction strings match the supplied package exactly. All ten images were fetched through the authenticated existing remote local-file serving endpoint and matched SHA256. The supplied XML is unchanged and server-accepted; schema_validation.json records controls and limitations. No annotation, draft, prediction or source-action label was prefilled. Browser visual interaction was not tested; API, server-parsed configuration, instruction binding and served image content were verified.\n\nSee task_source_mapping.json, image_hash_verification.json, schema_validation.json and REVIEW_INSTRUCTIONS.md. The supplied schema permits drawing one target but does not enforce the count; approved submissions must contain exactly one, checked after export. Rejected/needs_context may contain none.\n\nSQLite online backup was integrity-checked before creation, with original ownership/mode retained inside private/ (0700). Backup receipt contains path and SHA256. Projects 1–6, their tasks and annotations have identical database-content fingerprints before and after. Original screenshots/package files remain unchanged. No service restart, GPU job, inference, or training was performed. Existing ac_prepare:review_service remains the persistent service.\n''')
with (ROOT/'PROJECT.md').open('a') as f:f.write(f'\n## {datetime.datetime.now(datetime.timezone.utc).isoformat()} — independent development review imported\n- New Label Studio project {pid}, exactly ten source tasks with supplied unchanged XML. Served images and instruction strings verified; no annotations/predictions submitted.\n- {R.relative_to(ROOT)}: private online database backup, task mapping, image/schema validation and review/export instructions. Existing Projects 1–6 content fingerprints unchanged. Awaiting human review; no inference.\n')
log(f'Complete: project {pid}, 10 verified tasks; awaiting human annotations')
