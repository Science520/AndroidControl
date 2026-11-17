import base64,copy,datetime,hashlib,html,importlib.util,json,os,sqlite3
from pathlib import Path
import requests
from PIL import Image
O=Path(__file__).resolve().parent; B=O.parent;ROOT=B.parents[1];P=B/'prospective-grounding-20261114T153500Z';F=B/'prospective-form-fix-20261115';RT=B/'runtime/review'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def save(name,v): (O/name).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
def log(s):print(datetime.datetime.now(datetime.timezone.utc).isoformat(),s,flush=True)
def connect():
 s=requests.Session();key=json.loads((RT/'state/credentials.json').read_text())['api_key'];s.headers['Authorization']='Token '+key
 if '.' in key:
  r=s.post('http://127.0.0.1:8080/api/token/refresh',json={'refresh':key},timeout=30);r.raise_for_status();s.headers['Authorization']='Bearer '+r.json()['access']
 return s
def get(s,path):
 r=s.get('http://127.0.0.1:8080'+path,timeout=60);r.raise_for_status();return r.json()
def fingerprints(con):
 out={}
 for table in ['task','task_completion','tasks_annotationdraft','prediction','project']:
  where=' where id != 8' if table=='project' else ''
  rows=con.execute(f'select * from {table}{where} order by id').fetchall();out[table]={'rows':len(rows),'sha256':digest(rows)}
 return out
def field(a,n):return next(r['value'] for r in a['result'] if r['from_name']==n)
def box(a):return next(r for r in a['result'] if r['from_name']=='regions')
def panel(a,e,title):
 v=box(a)['value'];raw=base64.b64encode((P/e['image']).read_bytes()).decode();md={k:a.get(k) for k in ['id','created_at','updated_at','completed_by','user','annotation'] if k in a};md['fields']={r['from_name']:r['value'] for r in a['result']};rect=f'<rect x="{v["x"]}" y="{v["y"]}" width="{v["width"]}" height="{v["height"]}" fill="none" stroke="#2563eb" stroke-width="0.5"/>'
 return f'<section><h2>{html.escape(title)}</h2><div class="shot"><img src="data:image/png;base64,{raw}"/><svg viewBox="0 0 100 100" preserveAspectRatio="none">{rect}</svg></div><pre>{html.escape(json.dumps(md,indent=2,ensure_ascii=False))}</pre></section>'
def page(title,body):return '<!doctype html><meta charset="utf-8"><title>'+html.escape(title)+'</title><style>body{font:16px sans-serif;margin:24px}.panels{display:flex;gap:18px;align-items:flex-start}section{flex:1;min-width:250px}.shot{position:relative}img{width:100%;display:block}svg{position:absolute;inset:0;width:100%;height:100%}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:12px monospace}h2{font-size:18px}</style><h1>'+html.escape(title)+'</h1>'+body
if __name__=='__main__':
 for d in ['private','checkpoint','review']: (O/d).mkdir(exist_ok=True)
 os.chmod(O/'private',0o700);os.chmod(O/'checkpoint',0o700)
 (O/'.gitignore').write_text('private/\ncheckpoint/\n*.log\n__pycache__/\n')
 log('1/5 online SQLite backup and full preservation fingerprints before changes')
 con=sqlite3.connect(f'file:{RT}/state/label-studio/label_studio.sqlite3?mode=ro',uri=True);save('database_before.json',fingerprints(con));dst=O/'private/before.sqlite3';assert not dst.exists();dest=sqlite3.connect(dst);con.backup(dest);assert dest.execute('pragma integrity_check').fetchone()[0]=='ok';dest.close();os.chmod(dst,0o600)
 old={}
 for name in ['post-annotation-20261115','prospective-form-fix-20261115','prospective-grounding-20261114T153500Z','grounding-adjudication-20261114T142847Z','native-parser-audit-20261114T113243Z','native-eval-20261114T112308Z']:
  for f in (B/name).rglob('*'):
   if f.is_file():old[str(f.relative_to(ROOT))]=sha(f)
 save('historical_preservation.json',old)
 s=connect();project=get(s,'/api/projects/8/');save('checkpoint/project_before.json',project);assert project['label_config']==(F/'label_config.xml').read_text()
 listing=get(s,'/api/tasks/?project=8&page_size=100');listing=listing if isinstance(listing,list) else listing['tasks'];tasks=sorted([get(s,f'/api/tasks/{t["id"]}/') for t in listing],key=lambda t:t['id']);save('checkpoint/native_tasks.json',tasks);save('private/reviewer_directory.json',get(s,'/api/users/'))
 assert len(tasks)==20 and sum(len(t['annotations']) for t in tasks)==21 and sum(len(t['drafts']) for t in tasks)==1
 assert {a['id'] for t in tasks for a in t['annotations']}==set(range(57,78))
 log('2/5 retained 20 tasks, 21 submissions and draft106; validating image and instruction bindings')
 m=json.loads((P/'candidate_manifest.json').read_text());expected={e['example_id']:e for e in m['examples']};checks=[]
 for t in tasks:
  e=expected[t['data']['example_id']];assert t['data']['instruction']==e['instruction'];assert hashlib.sha256(e['instruction'].encode()).hexdigest()==e['instruction_sha256'];assert sha(P/e['image'])==e['image_sha256'];assert list(Image.open(P/e['image']).size)==e['original_size'];assert not t['predictions']
  for key,hashkey in [('source_observation_path','source_observation_sha256'),('raw_record_path','raw_record_sha256')]:assert sha(ROOT/e[key])==e[hashkey]
  rr=s.get('http://127.0.0.1:8080'+e['served_image'],timeout=60);rr.raise_for_status();assert hashlib.sha256(rr.content).hexdigest()==e['image_sha256']
  checks.append({'task_id':t['id'],'example_id':e['example_id'],'image_sha256':e['image_sha256'],'instruction_sha256':e['instruction_sha256'],'source_bindings_passed':True})
 save('source_checks.json',checks)
 log('3/5 preparing explicit user-authorized reconciliation operations; no native annotation writes')
 operations=[]
 for t in tasks:
  a=next(a for a in t['annotations'] if a['id']==58) if t['id']==68 else t['annotations'][0]
  assert t['id']==68 or len(t['annotations'])==1
  assert field(a,'functional_coverage')['choices']==['partial']
  assert field(a,'decision')['choices']==['approved']
  assert all(r.get('value',{}).get('rectanglelabels')!=['verified_action_region'] for r in a['result'])
  assert not any(r['from_name']=='interaction_evidence' for r in a['result'])
  operations.append({'task_id':t['id'],'source_annotation_id':a['id'],'source_result_sha256':digest(a['result']),'source_annotation_sha256':digest({k:v for k,v in a.items() if k!='created_ago'}),'source_drafts_sha256':digest([{k:v for k,v in d.items() if k!='created_ago'} for d in t['drafts']]),'changes':{'functional_coverage':['not_assessed'],'region_status':['not_testable'] if t['id']==76 else ['visually_identified','not_testable'],**({'decision':['needs_context']} if t['id']==76 else {})},'authority':'User instruction in this conversation; explicit metadata-only reconciliation; Task68 new submission58; Task76 needs_context'})
 plan={'version':'project8-human-reconciliation-v1','recorded_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'executed_by':'assistant','authority':'User expressly authorized corrections in conversation; no new native human submission or timestamp is asserted.','native_export_sha256':sha(O/'checkpoint/native_tasks.json'),'operations':operations,'inference_authorized':False};save('checkpoint/reconciliation.json',plan)
 log('4/5 Task68 side-by-side package, Task76 source presentation and all-task overlays')
 t=next(t for t in tasks if t['id']==68);e=expected[t['data']['example_id']];items=t['annotations']+t['drafts'];body='<p>Exact instruction: '+html.escape(e['instruction'])+'</p><p>Explicit user choice: submission58. Submission57 and draft106 remain preserved. Draft106 result equals submission57 exactly; submission58 changes rectangle geometry, region_status, result IDs and timestamps. Notes, decision, contrast and functional coverage agree. No geometry is reconciled or averaged.</p><div class="panels">'+''.join(panel(a,e,('Draft ' if i==2 else 'Annotation ')+str(a['id'])) for i,a in enumerate(items))+'</div>';assert items[0]['result']==items[2]['result'];(O/'review/task68_comparison.html').write_text(page('Task68 original versions',body))
 save('review/task68_original_versions.json',items)
 t=next(t for t in tasks if t['id']==76);e=expected[t['data']['example_id']];save('review/task76_source.json',e)
 (O/'review/task76_context.html').write_text(page('Task76: needs_context','<p>Exact instruction: '+html.escape(e['instruction'])+'</p><p>The visible magnifying-glass icon is distinct from an expanded search bar. No source correction or interaction is verified. User explicitly chose needs_context. Original rectangle retained.</p><div style="max-width:540px">'+panel(t['annotations'][0],e,'Original annotation66')+'</div><pre>'+html.escape(json.dumps(e,indent=2))+'</pre>'))
 for t in tasks:
  a=next(a for a in t['annotations'] if a['id']==58) if t['id']==68 else t['annotations'][0];e=expected[t['data']['example_id']]
  (O/f'review/task{t["id"]}.html').write_text(page(f'Task {t["id"]}',html.escape(e['instruction'])+'<div style="max-width:540px">'+panel(a,e,'Unmodified source annotation')+'</div>'))
 log('5/5 prepare form clarification; preserve control names and values, add explicit headings only')
 cfg=project['label_config']
 for fieldname,heading in [('region_status','Visual identity and interaction testability: visually_identified and not_testable can BOTH be selected.'),('functional_coverage','FUNCTIONAL COVERAGE (separate field): choose not_assessed when interactions were not tested. Partial requires at least one independently verified green region; it is NOT visual confidence.'),('decision','Visual review decision: approved, rejected, or needs_context.'),('contrast','Contrast category (visual review).')]:
  cfg=cfg.replace('<Choices name="'+fieldname+'"','<Header value="'+heading+'"/>\n<Choices name="'+fieldname+'"')
 cfg=cfg.replace('<Text name="instruction"','<Header value="Historical submissions remain unchanged. Final metadata corrections are stored in the project8-human-reconciliation-v1 canonical checkpoint; old submissions may still display partial."/>\n<Text name="instruction"')
 (O/'label_config.xml').write_text(cfg)
 assert fingerprints(con)==json.loads((O/'database_before.json').read_text());log('Prepared and backed up; no live mutations yet')
