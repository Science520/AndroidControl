import json,hashlib,requests,shutil,math,datetime,os
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=Path.cwd();P=ROOT/'experiments/remote_a100/native-grounding-20261114T092631Z'
def sha(p): return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
s=requests.Session();s.headers['Authorization']='Token '+json.loads((ROOT/'experiments/remote_a100/runtime/review/state/credentials.json').read_text())['api_key'];base='http://127.0.0.1:8080'
def get(path):r=s.get(base+path,timeout=60);r.raise_for_status();return r.json()
project=get('/api/projects/7/');assert project['label_config']==(P/'human_review/label_config.xml').read_text()
rows=[get(f'/api/tasks/{t["id"]}/') for t in get('/api/tasks/?project=7&page_size=100')['tasks']];assert len(rows)==10
save(R/'private/submitted_tasks.json',rows);os.chmod(R/'private/submitted_tasks.json',0o600)
manifest=json.loads((P/'development_dataset_manifest.json').read_text()); sources={e['example_id']:e for e in manifest['examples']}; original={t['data']['example_id']:t['data'] for t in json.loads((P/'human_review/label_studio_tasks.json').read_text())}
inputs=[];truth=[];audit=[];counts={d:0 for d in ['approved','rejected','needs_context']};(R/'images').mkdir()
for t in rows:
 e=sources[t['data']['example_id']];assert t['data']==original[e['example_id']];assert len(t['annotations'])==1 and not t.get('drafts') and not t.get('predictions')
 a=t['annotations'][0];assert not a['was_cancelled'];uid=a['completed_by'];uid=uid['id'] if isinstance(uid,dict) else uid;assert uid==1;assert a['created_at'] and a['updated_at']
 results=a['result']
 def choice(name):
  rr=[x for x in results if x['from_name']==name];assert len(rr)==1 and len(rr[0]['value']['choices'])==1;return rr[0]['value']['choices'][0]
 decision=choice('decision');contrast=choice('contrast');assert decision in counts;assert contrast in ['object','function','attribute','spatial','condition','other_or_not_applicable'];counts[decision]+=1
 ip=P/e['image'];assert sha(ip)==e['image_sha256'];img=s.get(base+t['data']['image'],timeout=60);img.raise_for_status();assert hashlib.sha256(img.content).hexdigest()==e['image_sha256']
 rects=[x for x in results if x['from_name']=='target'];box=None
 if decision=='approved':
  assert len(rects)==1;r=rects[0];v=r['value'];assert r['original_width']==e['original_size'][0] and r['original_height']==e['original_size'][1];assert r.get('image_rotation',0)==v.get('rotation',0)==0 and v['rectanglelabels']==['target'];x,y,w,h=[v[k] for k in ['x','y','width','height']];assert all(type(z) in (int,float) and math.isfinite(z) for z in [x,y,w,h]);assert x>=0 and y>=0 and w>0 and h>0 and x+w<=100 and y+h<=100
  ow,oh=e['original_size'];box=[x*ow/100,y*oh/100,(x+w)*ow/100,(y+h)*oh/100]
  dest=R/'images'/ip.name;shutil.copy2(ip,dest)
  inputs.append({'example_id':e['example_id'],'image':str(dest.relative_to(R)),'image_sha256':e['image_sha256'],'instruction':e['instruction'],'original_size':e['original_size'],'expected_processed_size':e['processed_size'],'expected_rendered_prompt_sha256':e['rendered_prompt_sha256']})
  truth.append({'example_id':e['example_id'],'task_id':t['id'],'episode_id':e['episode_id'],'box':box,'contrast':contrast,'annotation_id':a['id']})
 audit.append({'task_id':t['id'],'example_id':e['example_id'],'annotation_id':a['id'],'reviewer_id':uid,'created_at':a['created_at'],'updated_at':a['updated_at'],'decision':decision,'contrast':contrast,'annotation_sha256':hashlib.sha256(json.dumps(a,sort_keys=True).encode()).hexdigest(),'image_sha256':sha(ip),'source_instruction_sha256':hashlib.sha256(e['instruction'].encode()).hexdigest()})
assert len({x['example_id'] for x in audit})==10
for name in ['native_protocol.py','frozen_protocol.json','prompt_template.txt','cpu_validation.json','native_grounding_protocol.md']:shutil.copy2(P/name,R/name)
config=json.loads((R/'frozen_protocol.json').read_text());assert sha(R/'native_protocol.py')==config['parser_sha256'] and sha(R/'prompt_template.txt')==config['prompt_template_sha256']
(R/'model_inputs.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in inputs));(R/'ground_truth.evaluator_only.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in truth))
save(R/'review_validation.json',{'status':'passed','counts':counts,'reviewed':10,'approved':len(inputs),'audit':audit,'export_sha256':sha(R/'private/submitted_tasks.json'),'schema_unchanged':True,'human_decisions_modified':False})
save(R/'development_dataset_manifest.json',{'status':'reviewed_and_validated','approved_examples':len(inputs),'episodes':len({x['episode_id'] for x in truth}),'source_run':str(P),'model_inputs_sha256':sha(R/'model_inputs.jsonl'),'ground_truth_sha256':sha(R/'ground_truth.evaluator_only.jsonl'),'review_validation_sha256':sha(R/'review_validation.json')})
print(datetime.datetime.now(datetime.timezone.utc).isoformat(),'Review validation passed',counts,flush=True)
