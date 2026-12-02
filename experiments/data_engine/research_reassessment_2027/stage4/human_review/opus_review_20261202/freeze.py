import datetime,hashlib,json,pathlib,sqlite3,os,importlib.util
O=pathlib.Path(__file__).resolve().parent;H=O.parent;ST=H.parent;ROOT=ST.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((ST/'counterfactual_manifest.json').read_text())
for rel,v in manifest['files'].items():assert sha(ST/rel)==v['sha256']
c=sqlite3.connect('file:'+str(ROOT/'experiments/remote_a100/runtime/review/state/label-studio/label_studio.sqlite3')+'?mode=ro',uri=True);c.row_factory=sqlite3.Row;c.execute('BEGIN')
tasks=[dict(x) for x in c.execute('select * from task where project_id=14 order by id')];assert len(tasks)==24
expected={x['data']['review_id']:x['data'] for x in json.loads((H/'masked_tasks.json').read_text())}
credentials=json.loads((ROOT/'experiments/remote_a100/runtime/review/state/credentials.json').read_text())
reviewer=dict(c.execute('select id,email from htx_user where id=1').fetchone());assert reviewer['email']==credentials['username']
assert c.execute('select count(*) from tasks_annotationdraft where task_id in(select id from task where project_id=14)').fetchone()[0]==0
records=[]
for t in tasks:
 d=json.loads(t['data']);assert d==expected[d['review_id']]
 a=[dict(x) for x in c.execute('select * from task_completion where task_id=?',(t['id'],))];assert len(a)==1 and not a[0]['was_cancelled'] and a[0]['completed_by_id']==reviewer['id']
 assert datetime.datetime.fromisoformat(a[0]['updated_at'])>=datetime.datetime.fromisoformat(a[0]['created_at'])
 im=ROOT/'data/media'/d['image'].split('?d=')[1];assert sha(im)==im.stem.split('_')[-1]
 records.append({'review_id':d['review_id'],'task':t,'annotation':a[0],'screenshot_sha256':sha(im)})
export={'project_id':14,'reviewer':reviewer,'review_method':'Human verification after Codex preannotation for 23 tasks; not unassisted human blind review','exported_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'records':records}
p=O/'human_review_frozen.json'
with p.open('x') as f:json.dump(export,f,ensure_ascii=False,indent=2)
p.chmod(0o400)
receipt={'file':p.name,'sha256':sha(p),'tasks':24,'submitted_annotations':24,'drafts':0,'reviewer_id':reviewer['id'],'reviewer_matches_configured_account':True,'historical_artifacts_verified':75,'screenshot_hashes_verified':24,'protection':'Exclusive creation and mode 0400, hash sealed; not tamper-proof storage'}
(O/'human_export_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
spec=importlib.util.spec_from_file_location('up',H/'live_upload/upload.py');u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
(O/'preservation_before.json').write_text(json.dumps(u.snapshot(),indent=2)+'\n')
print('Frozen: 24 human submissions, zero drafts; SHA256',receipt['sha256'])
