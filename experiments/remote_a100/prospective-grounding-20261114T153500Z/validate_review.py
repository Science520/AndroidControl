"""Read-only human export validation. Never runs inference or writes annotations."""
import hashlib,json,math,sys
from pathlib import Path
from collections import Counter
import jsonschema
O=Path(__file__).resolve().parent
SCHEMA=json.loads((O/'clickable_region_schema.json').read_text())

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def require(ok,message):
 if not ok:raise ValueError(message)
def validate_record(record,expected,evidence_root=O):
 jsonschema.Draft202012Validator(SCHEMA).validate(record)
 for k in ['example_id','image_sha256','instruction_sha256','original_size']:require(record[k]==expected[k],f'{k} binding mismatch')
 w,h=record['original_size']
 def box(b):
  require(all(type(x) in (int,float) and math.isfinite(x) for x in b),'nonfinite/boolean rectangle')
  require(0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h,'rectangle outside image or zero extent')
 if record['visual_target_region'] is not None:box(record['visual_target_region'])
 evidence={e['evidence_id']:e for e in record['interaction_evidence']}
 require(len(evidence)==len(record['interaction_evidence']),'duplicate evidence id')
 for e in evidence.values():
  require(e['before_image_sha256']==expected['image_sha256'],'evidence from another screenshot')
  for a in e['artifacts']:
   p=(evidence_root/a['path']).resolve();require(p.is_relative_to(evidence_root.resolve()),'evidence path outside review package')
   require(p.is_file() and sha(p)==a['sha256'],'missing or changed evidence artifact')
 ids=set();referenced=set()
 for region in record['verified_action_region']:
  require(region['region_id'] not in ids,'duplicate region id');ids.add(region['region_id']);box(region['rectangle'])
  require(all(i in evidence for i in region['evidence_ids']),'missing region evidence reference')
  require(any(evidence[i]['extent_basis']!='point_only' for i in region['evidence_ids']),'single demonstrated point does not verify region extent')
  referenced.update(region['evidence_ids'])
 require(referenced==set(evidence),'unlinked evidence record')
 if record['verified_action_region']:
  require(record['region_status'] in ['interaction_verified','ambiguous'],'functional regions require verified or explicitly ambiguous status')
 return record

def convert_task(task,expected,evidence_root=O):
 d=task['data']
 require(set(d)=={'example_id','image','instruction','image_sha256','instruction_sha256'},'unexpected annotator data fields')
 for k in ['example_id','instruction','image_sha256','instruction_sha256']:require(d[k]==expected[k],f'task {k} changed')
 require(d['image']==expected['served_image'],'image URL changed')
 require(not task.get('predictions'),'predictions present before review freeze')
 require(not task.get('drafts'),'pending draft requires human resolution')
 annotations=task.get('annotations',[]);require(len(annotations)==1,'exactly one submitted annotation required; resolve revisions explicitly')
 a=annotations[0];require(not a.get('was_cancelled'),'cancelled submission')
 who=a.get('completed_by');who=who.get('id') if isinstance(who,dict) else who
 require(who is not None and a.get('created_at') and a.get('updated_at'),'review identity/timestamps missing')
 result=a['result']
 def choice(name):
  values=[r['value']['choices'] for r in result if r['from_name']==name]
  require(len(values)==1 and len(values[0])==1,f'{name}: one choice required');return values[0][0]
 notes=[r['value']['text'] for r in result if r['from_name']=='notes'];require(len(notes)==1,'notes required')
 visual=[];regions=[];evidence=[];evidence_ids={}
 for r in result:
  if r['from_name']!='regions':continue
  require(r['type']=='rectanglelabels','unexpected geometry type');v=r['value'];require(v.get('rotation',0)==0 and r.get('image_rotation',0)==0,'rotated rectangles not allowed')
  w,h=expected['original_size'];require([r['original_width'],r['original_height']]==[w,h],'rectangle dimensions changed')
  b=[v['x']*w/100,v['y']*h/100,(v['x']+v['width'])*w/100,(v['y']+v['height'])*h/100]
  if v['rectanglelabels']==['visual_target_region']:visual.append(b)
  elif v['rectanglelabels']==['verified_action_region']:
   ee=[x['value']['text'] for x in result if x['from_name']=='interaction_evidence' and x.get('id')==r['id']]
   require(len(ee)==1 and len(ee[0])==1,'each action region needs one evidence JSON object')
   payload=json.loads(ee[0][0]);require(set(payload)=={'control_identity','evidence'},'evidence JSON requires control_identity and evidence')
   ev=payload['evidence'];require(isinstance(ev,list) and ev,'nonempty evidence list required')
   for e in ev:
    eid=e['evidence_id']
    require(eid not in evidence_ids or evidence_ids[eid]==e,'conflicting evidence IDs')
    evidence_ids[eid]=e
   regions.append({'region_id':r['id'],'rectangle':b,'control_identity':payload['control_identity'],'evidence_ids':[e['evidence_id'] for e in ev]})
  else:raise ValueError('unknown region label')
 require(len(visual)<=1,'only one visual target allowed')
 record={'schema_version':'visual-action-regions-v1','example_id':expected['example_id'],'image_sha256':expected['image_sha256'],'instruction_sha256':expected['instruction_sha256'],'original_size':expected['original_size'],'decision':choice('decision'),'contrast':choice('contrast'),'visual_target_region':visual[0] if visual else None,'verified_action_region':regions,'interaction_evidence':list(evidence_ids.values()),'region_status':choice('region_status'),'functional_coverage':choice('functional_coverage'),'notes':'\n'.join(notes[0]),'reviewer':str(who),'submitted_at':a['updated_at']}
 return validate_record(record,expected,evidence_root)

def validate_export(tasks,manifest):
 expected={r['example_id']:r for r in manifest['examples']}
 require(len(tasks)==len(expected),'all imported tasks must have a decision')
 require(len({t['data']['example_id'] for t in tasks})==len(tasks),'duplicate task/example')
 records=[convert_task(t,expected[t['data']['example_id']]) for t in tasks]
 approved=[r for r in records if r['decision']=='approved'];source=[expected[r['example_id']] for r in approved]
 eps=Counter(r['episode_id'] for r in source);apps=Counter(r['application_package'] for r in source);contrasts=Counter(r['contrast'] for r in approved if r['contrast']!='other_or_not_applicable')
 coverage_ok=len(approved)>=18 and len(eps)>=8 and len(apps)>=7 and max(eps.values(),default=0)<=3 and sum(n>=2 for n in contrasts.values())>=2
 return {'review_structure_valid':True,'approved':len(approved),'episodes':dict(eps),'applications':dict(apps),'contrast':dict(contrasts),'coverage_gate_passed':coverage_ok,'inference_authorized':False,'requires':'Independent human assessment of evidence content/extent, source hashes and frozen export manifest before separately authorized inference.','records':records}
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('Usage: validate_review.py full_label_studio_export.json (read-only; never inference)')
 try:
  tasks=json.loads(Path(sys.argv[1]).read_text());manifest=json.loads((O/'candidate_manifest.json').read_text())
  print(json.dumps(validate_export(tasks,manifest),indent=2))
 except Exception as e:
  print(json.dumps({'review_structure_valid':False,'inference_authorized':False,'error':str(e)}));raise SystemExit(1)
