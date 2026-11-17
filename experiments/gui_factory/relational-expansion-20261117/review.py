from pathlib import Path
import json,hashlib,os,collections,requests,html
D=Path(__file__).resolve().parent;R=D.parents[2];F=D.parent;V=F/'learning-20261117-v2'
def save(n,x):(D/n).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return [json.loads(l) for l in p.read_text().splitlines()]
def main():
 print('Ranking eligible training screenshots only',flush=True)
 old={t['data']['image_sha256'] for t in json.loads((V/'annotation_queue/label_studio_tasks.json').read_text())}
 train=rows(V/'data/eligible_train.jsonl'); selected=[]; eps=collections.Counter();apps=collections.Counter(); fps=[];seen=set(old)
 near=lambda a,b:(a^b).bit_count()<=4
 banned=[int(r['perceptual_dhash'],16) for r in train if r['screenshot_sha256'] in old]
 while len(selected)<100:
  pool=[r for r in train if r['split']=='train' and r['screenshot_sha256'] not in seen and r['action']['action_type']==4 and not any(near(int(r['perceptual_dhash'],16),h) for h in fps+banned)]
  if not pool:break
  r=min(pool,key=lambda x:(eps[x['episode_id']],apps[x['app_id']],x['screenshot_sha256'],x['source_id']))
  selected.append(r);eps[r['episode_id']]+=1;apps[r['app_id']]+=1;seen.add(r['screenshot_sha256']);fps.append(int(r['perceptual_dhash'],16))
 tasks=[]
 for r in selected:
  img=R/r['screenshot'];h=r['screenshot_sha256'];assert sha(img)==h
  dest=R/'data/media/images'/img.name
  if not dest.exists():os.link(img,dest)
  assert sha(dest)==h
  tasks.append({'data':{k:r[k] for k in ('source_id','episode_id','step_id','app_id','instruction','instruction_sha256','source_object','source_record_sha256','license')}|{'image':'/data/local-files/?d=images/'+img.name,'image_sha256':h,'split':'train','instruction_origin':'AITW original source goal'}})
 save('candidate_groups.json',tasks)
 form='<View><Header value="Author two different next actions on this screen. A and B must refer to different visible targets. The original trajectory goal is provenance; it may require history."/><Text name="source_goal" value="$instruction"/><Image name="image" value="$image"/><RectangleLabels name="visual_targets" toName="image" canRotate="false"><Label value="A" background="#2e77cb"/><Label value="B" background="#b16a18"/></RectangleLabels><Header value="For each intent write a literal single-step instruction (1) and a meaning-preserving paraphrase (2). Do not simply copy the goal. Mark unclear groups as needs_context or reject; leave unsupported fields blank."/>'
 for a in ('A','B'):
  for i in (1,2):form+=f'<Header value="{a}{i}: exact human-authored wording"/><TextArea name="{a}{i}" toName="image" rows="2"/>'
 form+='<Header value="Record whether intent A or B matches a visible step of the original goal, or neither is demonstrably linked. A new alternate action is a human counterfactual, not an executed action."/><TextArea name="source_relationship" toName="image"/><Choices name="ambiguity" toName="image" required="true"><Choice value="clear"/><Choice value="ambiguous"/><Choice value="not_identifiable"/></Choices><Choices name="decision" toName="image" required="true"><Choice value="submit_for_independent_review"/><Choice value="needs_context"/><Choice value="reject"/></Choices><TextArea name="notes" toName="image"/></View>'
 (D/'label_config.xml').write_text(form)
 base='http://127.0.0.1:8080';session=requests.Session();session.trust_env=False;session.headers['Authorization']='Token '+json.loads((R/'experiments/remote_a100/runtime/review/state/credentials.json').read_text())['api_key']
 def api(method,p,**kw):
  resp=session.request(method,base+p,timeout=45,**kw);
  if not resp.ok:print(resp.text[:2000],flush=True)
  resp.raise_for_status();return resp.json()
 title='ACL 2027 · AITW relational authoring · 20261117'
 data=api('GET','/api/projects/',params={'page_size':100});projects=data['results'] if isinstance(data,dict) else data
 oldproj=[x for x in projects if x['title']==title];assert len(oldproj)<=1
 project=oldproj[0] if oldproj else api('POST','/api/projects/',json={'title':title,'label_config':form,'description':'Train-only authoring. Outputs are proposals, never automatic approvals; independent verification follows.','maximum_annotations':1})
 pid=project['id'];assert pid>9 and project['label_config']==form
 print('Dedicated project',pid,'eligible candidate count',len(tasks),flush=True)
 stor=api('GET','/api/storages/localfiles/',params={'project':pid})
 if not stor:api('POST','/api/storages/localfiles/',json={'project':pid,'path':str(R/'data/media/images'),'title':'Training screenshots (no sync)','synchronizable':False,'recursive_scan':False,'use_blob_urls':True,'regex_filter':'(?!)'})
 def actual():
  x=api('GET','/api/tasks/',params={'project':pid,'page_size':100});return x.get('tasks',x.get('results',[])) if isinstance(x,dict) else x
 if not actual():save('import_receipt.json',api('POST',f'/api/projects/{pid}/import',json=tasks))
 a=actual();assert {t['data']['source_id'] for t in a}=={t['data']['source_id'] for t in tasks} and len(a)==len(tasks)
 for i,t in enumerate(tasks):
  resp=session.get(base+t['data']['image'],timeout=30);resp.raise_for_status();assert hashlib.sha256(resp.content).hexdigest()==t['data']['image_sha256']
  if i%25==0:print('Served screenshot hashes checked:',i+1,flush=True)
 save('review_receipt.json',dict(project=pid,groups=len(a),episodes=len(eps),apps=apps,task_ids=[t['id'] for t in a],human_approved_by_pipeline=0,served_hashes_verified=True))
 print('Verified project import',flush=True)
if __name__=='__main__':main()
