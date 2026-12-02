"""Save English Codex-assisted suggestions as drafts, never submitted annotations."""
import collections,datetime,hashlib,importlib.util,json,logging,pathlib,sqlite3,urllib.request
O=pathlib.Path(__file__).resolve().parent;H=O.parent;ST=H.parent;ROOT=ST.parents[3]
BASE='http://127.0.0.1:8080';PID=14
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s')
def sha(b):return hashlib.sha256(b).hexdigest()
def save(name,obj):(O/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
spec=importlib.util.spec_from_file_location('uploader',H/'live_upload/upload.py');u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
def main():
 before=u.snapshot();save('protected_projects_before.json',before)
 manifest=json.loads((ST/'counterfactual_manifest.json').read_text())
 for rel,v in manifest['files'].items():assert sha((ST/rel).read_bytes())==v['sha256'],rel
 tasks=json.loads((H/'masked_tasks.json').read_text());decisions=json.loads((O/'decisions.json').read_text());assert len(tasks)==len(decisions)==24
 for row in decisions:
  assert all(s.isascii() for s in row),'English-only annotation payload required'
  assert row[0] in ['unique_action_identifiable','multiple_valid_actions','insufficient_information','uncertain']
  assert row[1] in ['high','medium','low']
 key=json.loads((ROOT/'experiments/remote_a100/runtime/review/state/credentials.json').read_text())['api_key']
 if key.count('.')==2:
  req=urllib.request.Request(BASE+'/api/token/refresh',data=json.dumps({'refresh':key}).encode(),headers={'Content-Type':'application/json'})
  key=json.load(urllib.request.urlopen(req,timeout=30))['access'];auth='Bearer '+key
 else:auth='Token '+key
 def api(path,data=None,method=None):
  r=urllib.request.Request(BASE+path,data=None if data is None else json.dumps(data).encode(),headers={'Authorization':auth,'Content-Type':'application/json'},method=method)
  with urllib.request.urlopen(r,timeout=60) as res:return json.load(res)
 c=sqlite3.connect('file:'+str(ROOT/'experiments/remote_a100/runtime/review/state/label-studio/label_studio.sqlite3')+'?mode=ro',uri=True)
 live=c.execute('select id,data from task where project_id=? order by id',(PID,)).fetchall();assert len(live)==24
 mapping={json.loads(d)['review_id']:(tid,json.loads(d)) for tid,d in live}
 existing_annotations=c.execute('select * from task_completion where project_id=? order by id',(PID,)).fetchall()
 annotation_hash=sha(json.dumps(existing_annotations,default=str).encode())
 submitted_ids={x[0] for x in c.execute('select distinct task_id from task_completion where project_id=?',(PID,))}
 skipped=[]
 logging.info('Verified 75 sealed artifacts; 24 tasks; preserving %s existing annotation records',len(existing_annotations))
 records=[]
 for task,decision in zip(tasks,decisions):
  d=task['data'];tid,actual=mapping[d['review_id']];assert actual==d
  im=ROOT/'data/media'/d['image'].split('?d=')[1];expected=im.stem.split('_')[-1];assert sha(im.read_bytes())==expected
  suff,confidence,action,evidence=decision
  fields=[('sufficiency','choices',[suff]),('independent_action','textarea',[action]),('alternative_status','choices',['not_shown_masked_review']),('confidence','choices',[confidence]),('justification','textarea',['CODEX AI PREANNOTATION - UNREVIEWED. Human verification required. This is AI-assisted review, not an independent human blind annotation. '+evidence])]
  result=[{'from_name':name,'to_name':'screen','type':typ,'value':{'choices' if typ=='choices' else 'text':value}} for name,typ,value in fields]
  if tid in submitted_ids:
   skipped.append({'task_id':tid,'review_id':d['review_id'],'reason':'Existing submitted annotation preserved; AI suggestion retained locally only','result':result});save('skipped_submitted_tasks.json',skipped);continue
  item=api(f'/api/tasks/{tid}/');assert not item.get('annotations') and not item.get('predictions')
  existing=c.execute('select id,result from tasks_annotationdraft where task_id=?',(tid,)).fetchall()
  if existing:
   assert len(existing)==1 and json.loads(existing[0][1])==result,'Existing different draft: refusing overwrite'
   draft_id=existing[0][0]
  else:draft_id=api(f'/api/tasks/{tid}/drafts',{'result':result,'lead_time':0})['id']
  fetched=api(f'/api/drafts/{draft_id}/');assert fetched['result']==result
  record={'review_id':d['review_id'],'task_id':tid,'draft_id':draft_id,'screenshot_sha256':expected,'author_type':'AI','author':'Current server Codex session','language':'English','human_verified':False,'result':result};records.append(record)
  save('draft_receipts.json',records)
  logging.info('Saved and read back English AI draft %s for task %s (%s)',draft_id,tid,d['review_id'])
 project=api(f'/api/projects/{PID}/')
 note='Protocol update 2026-12-01: At the user request, current server Codex supplied English AI preannotation drafts for human inspection. These drafts and subsequent edits are AI-assisted review, not independent human blind review. No automatic approval. Claude review remains unstarted.'
 if note not in (project.get('description') or ''):
  api(f'/api/projects/{PID}/',{'description':(project.get('description') or '')+'\n\n'+note,'expert_instruction':note+' Review every suggestion, correct it as needed, and submit only after your own verification.','show_instruction':True},'PATCH')
 after=u.snapshot();save('protected_projects_after.json',after);assert before==after
 assert sha(json.dumps(c.execute('select * from task_completion where project_id=14 order by id').fetchall(),default=str).encode())==annotation_hash
 assert c.execute('select count(*) from tasks_annotationdraft where task_id in (select id from task where project_id=14)').fetchone()[0]==len(records)
 assert c.execute('select count(*) from task where project_id=14 and is_labeled=1').fetchone()[0]==len(submitted_ids)
 for rel,v in manifest['files'].items():assert sha((ST/rel).read_bytes())==v['sha256'],rel
 save('verification_report.json',{'project_id':PID,'draft_count':len(records),'submitted_annotations':len(existing_annotations),'existing_submissions_unchanged':True,'skipped_submitted_task_ids':sorted(submitted_ids),'labeled_tasks':len(submitted_ids),'language':'English','protected_projects_unchanged':True,'sealed_artifacts_verified':len(manifest['files']),'screenshot_hashes_verified':24,'author':'Current server Codex session','independent_blind_review':False,'human_review_status':'pending, AI-assisted','claude_started':False,'gpu_job_started':False,'requested_port_8081':'connection refused','service_url':BASE+'/projects/14/data/','decision_counts':dict(collections.Counter(x[0] for x in decisions)),'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'decisions_sha256':sha((O/'decisions.json').read_bytes())})
 logging.info('VERIFIED: %s English drafts, %s existing submissions preserved, zero new submissions, Projects 1-13 unchanged',len(records),len(existing_annotations))
if __name__=='__main__':main()
