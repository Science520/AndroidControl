"""Verified, resumable import of the sealed masked package; no annotation writes."""
import datetime,hashlib,json,logging,pathlib,shutil,sqlite3,urllib.request,urllib.parse,http.cookiejar
O=pathlib.Path(__file__).resolve().parent
H=O.parent; ST=H.parent; ROOT=ST.parents[3]
BASE='http://127.0.0.1:8080'
TITLE='Stage 4 · Context Sufficiency Review'
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s')
def digest(b):return hashlib.sha256(b).hexdigest()
def save(name,obj): (O/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def snapshot():
 c=sqlite3.connect('file:'+str(ROOT/'experiments/remote_a100/runtime/review/state/label-studio/label_studio.sqlite3')+'?mode=ro',uri=True)
 out={}
 with c:
  for (table,) in c.execute("select name from sqlite_master where type='table' order by name").fetchall():
   cols=[x[1] for x in c.execute('pragma table_info("'+table+'")')]
   where='id between 1 and 13' if table=='project' else 'project_id between 1 and 13' if 'project_id' in cols else 'task_id in (select id from task where project_id between 1 and 13)' if 'task_id' in cols else None
   if where:
    rows=c.execute('select * from "'+table+'" where '+where+' order by rowid').fetchall()
    out[table]={'count':len(rows),'sha256':digest(json.dumps(rows,default=str,separators=(',',':')).encode())}
 c.close();return out

def main():
 manifest=json.loads((ST/'counterfactual_manifest.json').read_text())
 for rel,v in manifest['files'].items():assert digest((ST/rel).read_bytes())==v['sha256'],rel
 logging.info('Source verified: %d historical artifact hashes',len(manifest['files']))
 tasks=json.loads((H/'masked_tasks.json').read_text());assert len(tasks)==24
 assert len({t['data']['review_id'] for t in tasks})==24
 rows=[]
 for t in tasks:
  assert set(t)=={'data'} and set(t['data'])=={'review_id','review_mode','image','visible_context'}
  d=t['data'];assert d['review_id'].startswith('masked-')
  rel=urllib.parse.parse_qs(urllib.parse.urlsplit(d['image']).query)['d'][0]
  sha=pathlib.Path(rel).stem.split('_')[-1]
  source=ROOT/'experiments/data_engine/data/android_control/images'/sha[:2]/(sha+'.png')
  assert digest(source.read_bytes())==sha
  served=ROOT/'data/media'/rel
  if not served.exists():
   served.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,served)
   logging.info('Recovered missing serving copy: %s',d['review_id'])
  assert digest(served.read_bytes())==sha
  rows.append({'review_id':d['review_id'],'image_url':d['image'],'screenshot_sha256':sha,'source_data_sha256':digest(json.dumps(d,sort_keys=True,separators=(',',':')).encode())})
 credentials=json.loads((ROOT/'experiments/remote_a100/runtime/review/state/credentials.json').read_text())
 key=credentials['api_key']
 cookies=http.cookiejar.CookieJar();browser=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookies))
 browser.open(BASE+'/user/login/',timeout=30).read()
 csrf=next(x.value for x in cookies if x.name=='csrftoken')
 form=urllib.parse.urlencode({'csrfmiddlewaretoken':csrf,'email':credentials['username'],'password':credentials['password']}).encode()
 with browser.open(urllib.request.Request(BASE+'/user/login/?next=/',data=form,headers={'Referer':BASE+'/user/login/'}),timeout=30) as login:
  assert '/user/login' not in login.url,'Web session login failed'
 if key.count('.')==2:
  req=urllib.request.Request(BASE+'/api/token/refresh',data=json.dumps({'refresh':key}).encode(),headers={'Content-Type':'application/json'})
  key=json.load(urllib.request.urlopen(req,timeout=30))['access'];auth='Bearer '+key
 else:auth='Token '+key
 def req(path,data=None):
  headers={'Authorization':auth}
  if data is not None:headers['Content-Type']='application/json'
  try:
   with browser.open(urllib.request.Request(BASE+path,data=None if data is None else json.dumps(data).encode(),headers=headers),timeout=90) as r:return r.read(),r.headers,r.url
  except urllib.error.HTTPError as e:
   logging.error('HTTP %s for %s: %s',e.code,path,e.read().decode()[:3000]);raise
 def api(path,data=None):return json.loads(req(path,data)[0])
 for row in rows:
  b,headers,url=req(row['image_url']);assert digest(b)==row['screenshot_sha256'];assert headers.get_content_type()=='image/png'
 logging.info('24 original screenshots and authenticated HTTP image responses hash verified')
 before=snapshot()
 if (O/'preservation_before.json').exists():assert before==json.loads((O/'preservation_before.json').read_text())
 else:save('preservation_before.json',before)
 listing=api('/api/projects/?page_size=100');projects=listing['results'] if isinstance(listing,dict) else listing
 assert not isinstance(listing,dict) or not listing.get('next')
 matches=[p for p in projects if p['title']==TITLE]
 receipt_path=O/'creation_receipt.json'
 if matches:
  assert len(matches)==1 and receipt_path.exists(),'Existing matching project: do not duplicate or adopt without receipt'
  pid=matches[0]['id'];assert json.loads(receipt_path.read_text())['project_id']==pid
 else:
  assert not receipt_path.exists(),'Creation receipt exists: investigate before any new create'
  result=api('/api/projects/',{'title':TITLE,'label_config':(H/'label_config.xml').read_text(),'maximum_annotations':1,'show_collab_predictions':False,'evaluate_predictions_automatically':False,'reveal_preannotations_interactively':False,'show_ground_truth_first':False,'description':'Stage 4 independent context sufficiency — masked pilot\n\nOne primary human reviewer. Submit one independent annotation per task. Claude Opus 5.5 blind review follows only after all 24 human annotations are submitted. No automatic approval.','expert_instruction':'Review only the screenshot, goal and previous observed actions. One primary human reviewer; no second human review required. Claude independent review remains disabled until all 24 human annotations are submitted.'})
  pid=result['id'];assert pid>13
  save('creation_receipt.json',{'project_id':pid,'project_url':BASE+f'/projects/{pid}/data/','title':TITLE,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
 logging.info('Project %s identified; creation receipt persisted',pid)
 detail=api(f'/api/projects/{pid}/');assert detail['maximum_annotations']==1
 assert detail['label_config'].strip()==(H/'label_config.xml').read_text().strip()
 c=sqlite3.connect('file:'+str(ROOT/'experiments/remote_a100/runtime/review/state/label-studio/label_studio.sqlite3')+'?mode=ro',uri=True)
 count=c.execute('select count(*) from task where project_id=?',(pid,)).fetchone()[0]
 if count==0:
  imported=api(f'/api/projects/{pid}/import?return_task_ids=true',tasks);save('import_receipt.json',imported)
 elif count!=24:raise RuntimeError('Partial import detected; refusing duplicate retry')
 live=c.execute('select id,data,is_labeled,total_annotations,total_predictions,overlap from task where project_id=? order by id',(pid,)).fetchall();assert len(live)==24
 expected={x['data']['review_id']:x['data'] for x in tasks};seen=set()
 for tid,raw,labeled,annotations,predictions,overlap in live:
  d=json.loads(raw);assert d==expected[d['review_id']];assert not labeled and annotations==predictions==0 and overlap==1
  item=api(f'/api/tasks/{tid}/');assert item['data']==d;assert not item.get('annotations') and not item.get('predictions')
  image_bytes,_,_=req(d['image']);assert digest(image_bytes)==next(row['screenshot_sha256'] for row in rows if row['review_id']==d['review_id'])
  page,headers,url=req(f'/projects/{pid}/data/?task={tid}');assert headers.get_content_type()=='text/html' and '/user/login' not in url
  seen.add(d['review_id'])
  next(row for row in rows if row['review_id']==d['review_id'])['label_studio_task_id']=tid
 assert seen==set(expected)
 assert c.execute('select count(*) from tasks_annotationdraft where task_id in (select id from task where project_id=?)',(pid,)).fetchone()[0]==0
 c.close()
 after=snapshot();save('preservation_after.json',after);assert before==after,'Existing project-linked records changed'
 for rel,v in manifest['files'].items():assert digest((ST/rel).read_bytes())==v['sha256'],rel
 report={'project_id':pid,'project_url':BASE+f'/projects/{pid}/data/','title':TITLE,'task_count':24,'maximum_annotations':1,'annotations':0,'predictions':0,'drafts':0,'source_manifest_sha256':digest((ST/'counterfactual_manifest.json').read_bytes()),'masked_tasks_sha256':digest((H/'masked_tasks.json').read_bytes()),'label_config_sha256':digest((H/'label_config.xml').read_bytes()),'historical_artifacts_verified':len(manifest['files']),'original_and_served_screenshot_hashes_verified':24,'task_api_and_html_routes_accessible':24,'browser_rendering_tested':False,'projects_1_to_13_records_unchanged':before==after,'tasks':rows,'ai_review_started':False,'gpu_work_started':False}
 save('verification_report.json',report)
 logging.info('VERIFIED project %s: 24 exact tasks, 24 screenshot hashes, zero annotations; all protected records unchanged',pid)
if __name__=='__main__':main()
