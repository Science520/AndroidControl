"""New blind, visual-only training-source review queue; never edit old projects."""
import collections,hashlib,json,pathlib,shutil,sqlite3,time
from androidcontrol_annotation.io import Config
from androidcontrol_annotation.service import rest,ensure_storage
P=pathlib.Path(__file__).resolve().parents[1];ROOT=P.parents[2];Q=P/'annotation_queue';Q.mkdir(exist_ok=True)
def save(n,x):(Q/n).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
rows=[json.loads(l) for l in (P/'data/eligible_train.jsonl').read_text().splitlines()];groups=collections.defaultdict(list)
for r in rows:groups[r['screenshot_sha256']].append(r)
ranked=[]
for h,rs in groups.items():
 gesture=[r for r in rs if r['action']['action_type']==4]
 if not gesture:continue
 n=len({json.dumps(r['action'],sort_keys=True) for r in rs})
 ranked.append((-n,h,sorted(gesture,key=lambda r:r['source_id'])[0],rs))
selected=[];ep=collections.Counter()
for score,h,r,rs in sorted(ranked,key=lambda x:(x[0],x[1])):
 if ep[r['episode_id']]>=2:continue
 selected.append((r,rs,-score));ep[r['episode_id']]+=1
 if len(selected)==10:break
cfg=Config(ROOT/'experiments/remote_a100/runtime/review/config.yaml');cfg.url='http://127.0.0.1:8081'
private=P/'private';private.mkdir(mode=0o700,exist_ok=True)
db=cfg.state_root/'label-studio/label_studio.sqlite3'
with sqlite3.connect(f'file:{db}?mode=ro',uri=True) as src,sqlite3.connect(private/'before_new_review_project.sqlite3') as dst:src.backup(dst)
(private/'before_new_review_project.sqlite3').chmod(0o600)
tasks=[];evidence=[]
for r,rs,n in selected:
 dest=cfg.media/'images'/(r['screenshot_sha256']+'.png')
 if dest.exists():assert sha(dest)==r['screenshot_sha256']
 else:shutil.copy2(ROOT/r['screenshot'],dest)
 assert sha(dest)==r['screenshot_sha256']
 tasks.append({'data':{'source_id':r['source_id'],'image':'/data/local-files/?d=images/'+dest.name,'instruction':r['instruction'],'image_sha256':r['screenshot_sha256'],'instruction_sha256':r['instruction_sha256']}})
 evidence.append({'source_id':r['source_id'],'episode_id':r['episode_id'],'priority_source_action_variants':n,'reason':'Source action disagreement is a review candidate, not a proven label error; no model output used','related_source_ids':[x['source_id'] for x in rs],'raw_source_actions':[x['action'] for x in rs]})
form='<View><Header value="AITW training-source review: visual identification only"/><Header value="Source goals can require history. Use needs_context if a unique visible target cannot be identified. Approval does not authorize automatic training use."/><Text name="instruction" value="$instruction"/><Image name="image" value="$image"/><RectangleLabels name="regions" toName="image" canRotate="false"><Label value="visual_target_region" background="#2563eb"/></RectangleLabels><Header value="Interaction not tested: functional coverage remains not_assessed; testability not_testable. No verified action region is requested."/><Choices name="decision" toName="image" choice="single" required="true"><Choice value="approved"/><Choice value="rejected"/><Choice value="needs_context"/></Choices><TextArea name="notes" toName="image" required="true"/></View>'
(Q/'label_config.xml').write_text(form);save('label_studio_tasks.json',tasks);save('private_ranking_evidence.json',evidence)
# Dedicated project with no prefilled predictions/annotations; existing projects untouched.
project=rest(cfg,'POST','/api/projects/',json={'title':'GUI Factory · AITW source conflicts · 20261117 v2','description':'Blind visual-only review from training-source episodes; no model predictions, no auto-approval or automatic training inclusion. Preserve all existing projects.','label_config':form,'show_skip_button':True,'maximum_annotations':1})
pid=project['id'];save('created_project.json',{'project_id':pid,'url':f'{cfg.url}/projects/{pid}/data/','created_at':time.strftime('%FT%TZ',time.gmtime())});assert pid>8
ensure_storage(cfg,pid)
receipt=rest(cfg,'POST',f'/api/projects/{pid}/import',json=tasks);save('import_receipt.json',receipt)
created=rest(cfg,'GET',f'/api/projects/{pid}/tasks/?page_size=100');save('task_ids.json',created if isinstance(created,list) else {'response':created})
print('Created new blind review project',pid,'with',len(tasks),'tasks; no annotations or predictions supplied',flush=True)
