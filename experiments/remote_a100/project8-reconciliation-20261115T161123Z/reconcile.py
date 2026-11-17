"""Explicit, hash-bound reconciliation projection; never updates Label Studio records."""
import copy,importlib.util,json
from pathlib import Path
from prepare import O,P,F,digest,sha
spec=importlib.util.spec_from_file_location('review_v11',F/'validate_review.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
def require(ok,msg):
 if not ok:raise ValueError(msg)
def project(tasks,plan):
 require(plan['version']=='project8-human-reconciliation-v1','unknown reconciliation version')
 require(plan['inference_authorized'] is False,'reconciliation cannot authorize inference')
 require(len(tasks)==20 and {t['id'] for t in tasks}==set(range(68,88)),'unexpected task population')
 ops=plan['operations'];require(len(ops)==20 and {r['task_id'] for r in ops}=={t['id'] for t in tasks},'one operation per task required')
 index={t['id']:t for t in tasks};out=[]
 for op in ops:
  t=index[op['task_id']];tid=t['id'];require(bool(op['authority']),'missing human authorization')
  choices=[a for a in t['annotations'] if a['id']==op['source_annotation_id']];require(len(choices)==1,'source annotation missing or duplicated');a=choices[0]
  require(a['id']==(58 if tid==68 else tid-10),'source selection differs from explicit authorization')
  require(digest(a['result'])==op['source_result_sha256'],'source result changed')
  require(digest({k:w for k,w in a.items() if k!='created_ago'})==op['source_annotation_sha256'],'source provenance changed')
  require(digest([{k:w for k,w in d.items() if k!='created_ago'} for d in t['drafts']])==op['source_drafts_sha256'],'draft history changed')
  allowed={'functional_coverage':['not_assessed'],'region_status':['not_testable'] if tid==76 else ['visually_identified','not_testable'],**({'decision':['needs_context']} if tid==76 else {})}
  require(op['changes']==allowed,'unauthorized reconciliation changes')
  pt=copy.deepcopy(t);pa=copy.deepcopy(a)
  for name,val in op['changes'].items():
   rs=[r for r in pa['result'] if r['from_name']==name];require(len(rs)==1,'missing or duplicate control');rs[0]['value']['choices']=val
  # Ephemeral single-source projection, NOT a mutation or deletion of native history.
  pt['annotations']=[pa];pt['drafts']=[]
  require([r for r in a['result'] if r['from_name']=='regions']==[r for r in pa['result'] if r['from_name']=='regions'],'geometry altered')
  require(all(r['value'].get('rectanglelabels')!=['verified_action_region'] for r in pa['result']),'unverified action region')
  require(not any(r['from_name']=='interaction_evidence' for r in pa['result']),'unexpected interaction evidence')
  out.append(pt)
 return out

def validate(tasks,plan,manifest):
 pt=project(tasks,plan);result=v.validate_export(pt,manifest)
 for record,t in zip(result['records'],pt):
  require(record['functional_coverage']=='not_assessed' and not record['verified_action_region'] and not record['interaction_evidence'],'incorrect functional semantics')
 return pt,result
if __name__=='__main__':
 tasks=json.loads((O/'checkpoint/native_tasks.json').read_text());plan=json.loads((O/'checkpoint/reconciliation.json').read_text())
 require(sha(O/'checkpoint/native_tasks.json')==plan['native_export_sha256'],'native export changed')
 _,r=validate(tasks,plan,json.loads((P/'candidate_manifest.json').read_text()));print(json.dumps({k:x for k,x in r.items() if k!='records'},indent=2))
