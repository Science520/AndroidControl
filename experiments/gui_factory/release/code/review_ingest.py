"""Validate a new human export; retain source history, no automatic approvals or LS writes."""
import argparse,datetime,json,math,shutil,sqlite3
from common import *
def validate_export(tasks,expected):
 if len(tasks)!=len(expected):raise ValueError('all queued tasks need a submitted decision')
 output=[];seen=set()
 for t in tasks:
  d=t['data'];sid=d['source_id']
  if sid in seen or sid not in expected:raise ValueError('unknown/duplicate source id')
  seen.add(sid)
  if d!=expected[sid]:raise ValueError('image/instruction data changed')
  if t.get('predictions') or t.get('drafts') or len(t.get('annotations',[]))!=1:raise ValueError('predictions, draft or revisions require explicit independent reconciliation')
  a=t['annotations'][0];who=a.get('completed_by');who=who.get('id') if isinstance(who,dict) else who
  if who is None or a.get('was_cancelled'):raise ValueError('submitted human identity required')
  for k in ['created_at','updated_at']:datetime.datetime.fromisoformat(a[k].replace('Z','+00:00'))
  decisions=[x['value']['choices'] for x in a['result'] if x['from_name']=='decision']
  if len(decisions)!=1 or len(decisions[0])!=1 or decisions[0][0] not in ['approved','rejected','needs_context']:raise ValueError('invalid decision')
  notes=[x['value']['text'] for x in a['result'] if x['from_name']=='notes']
  if len(notes)!=1 or not notes[0] or not all(isinstance(x,str) and x.strip() for x in notes[0]):raise ValueError('notes missing')
  rects=[x for x in a['result'] if x['type']=='rectanglelabels'];boxes=[]
  for r in rects:
   v=r['value'];w,h=r['original_width'],r['original_height']
   if type(w) is not int or type(h) is not int or w<=0 or h<=0 or not all(type(v.get(k)) in [int,float] and math.isfinite(v[k]) for k in ['x','y','width','height']):raise ValueError('invalid numeric rectangle metadata')
   if v['rectanglelabels']!=['visual_target_region'] or v.get('rotation',0)!=0 or r.get('image_rotation',0)!=0:raise ValueError('invalid region type/rotation')
   b=[v['x']*w/100,v['y']*h/100,(v['x']+v['width'])*w/100,(v['y']+v['height'])*h/100]
   if not all(type(n) in [int,float] and math.isfinite(n) for n in b) or not (0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h):raise ValueError('invalid geometry')
   boxes.append({'box':b,'original_size':[w,h]})
  decision=decisions[0][0]
  if len(boxes)>1 or (decision=='approved' and len(boxes)!=1):raise ValueError('one visual box required for approval')
  output.append({'source_id':sid,'source_task_id':t['id'],'source_annotation_id':a['id'],'reviewer':who,'submitted_at':a['updated_at'],'decision':decision,'visual_target_region':boxes[0] if boxes else None,'verified_action_region':[],'interaction_evidence':[],'functional_coverage':'not_assessed','interaction_testability':'not_testable','image_sha256':d['image_sha256'],'instruction_sha256':d['instruction_sha256'],'notes':notes[0],'authority':'submitted_human_visual_annotation','inference_authorized':False})
 return output
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--export',required=True);ap.add_argument('--queue',required=True);ap.add_argument('--out',required=True);a=ap.parse_args();out=Path(a.out);assert not out.exists(),'new immutable checkpoint directory required';tasks=json.loads(Path(a.export).read_text());queue=json.loads(Path(a.queue).read_text());expected={t['data']['source_id']:t['data'] for t in queue};records=validate_export(tasks,expected)
 images=Path(a.queue).parent/'images'
 from PIL import Image
 for r in records:
  p=images/(r['image_sha256']+'.png');assert sha(p)==r['image_sha256']
  if r['visual_target_region']:assert list(Image.open(p).size)==r['visual_target_region']['original_size']
 out.mkdir(parents=True);shutil.copyfile(a.export,out/'native_export.json');save(out/'human_records.json',records);save(out/'incremental_update_plan.json',{'affected_source_ids':[r['source_id'] for r in records],'embedding_jobs':[],'reason':'unchanged screenshot/instruction hashes allow reuse; target labels do not enter encoder inputs','relation_update':'append human evidence channel, keep source and machine evidence; no automatic complementarity declaration','training_split_assignment':'unchanged; human visual approval does not override source split','automatic_model_predictions':False});m=seal(out,{'kind':'human-review-checkpoint-v1','export_sha256':sha(a.export),'queue_sha256':sha(a.queue),'created_at':now()})
 c=sqlite3.connect(BASE/'queue/relations.sqlite3');c.execute('create table if not exists human_reviews(checkpoint text, source_id text, payload text, primary key(checkpoint,source_id))')
 for r in records:c.execute('insert or ignore into human_reviews values(?,?,?)',(m['manifest_id'],r['source_id'],json.dumps(r)))
 c.commit();c.close();log('New verified human checkpoint '+m['manifest_id']+'; no automatic training or inference launch')
