import collections,importlib.util,json,sqlite3,time
import numpy as np
from common import *
O=BASE/'runs/verification_v1';O.mkdir(parents=True,exist_ok=True);log('1/4 verify all immutable imported datasets and completed job manifests')
verified=[]
for root in [BASE/'datasets/amex_sample',BASE/'datasets/unigui_sample',BASE/'datasets/unified_v1',BASE/'datasets/unified_v2',BASE/'runs/representations_v1',BASE/'runs/teacher_v1',BASE/'runs/relations_v1',BASE/'runs/training_readiness_v1']:
 for p in root.rglob('manifest.json'):
  m=json.loads(p.read_text());check=dict(m);mid=check.pop('manifest_id');assert digest(check)==mid,p
  for f in m['files']:assert sha(p.parent/f['path'])==f['sha256'],f['path']
  verified.append({'path':str(p.relative_to(BASE)),'files':len(m['files']),'manifest_id':mid})
log('2/4 validate representations and input separation')
E=BASE/'runs/representations_v1';shapes={}
for name in ['screenshot_embeddings','instruction_embeddings','region_embeddings','temporal_embeddings','episode_embeddings']:
 arr=np.load(E/(name+'.npy'),mmap_mode='r');assert arr.ndim==2 and arr.shape[1]==2048 and np.isfinite(arr).all();shapes[name]=list(arr.shape)
 if name in ['screenshot_embeddings','instruction_embeddings','region_embeddings']:assert np.allclose(np.linalg.norm(arr,axis=1),1,atol=1e-4)
rows=list(readl(BASE/'datasets/unified_v2/pilot.jsonl'));assert all(r['split'] in ['train','unassigned'] for r in rows);guard=json.loads((BASE/'datasets/unified_v2/split_guard.json').read_text());assert all(r['dataset_id']!='androidcontrol' or r['episode_id'] not in guard['excluded_androidcontrol_episodes'] for r in rows)
F=ROOT/'experiments/remote_a100/prospective-grounding-20261114T153500Z/frozen';spec=importlib.util.spec_from_file_location('factory_parser',F/'parser_v2.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
for p in readl(BASE/'runs/teacher_v1/candidates.jsonl'):
 assert p['human_approved'] is False and p['authority']=='machine_generated_candidate';assert mod.audit(p['raw_response'],p['processed_size'],p['original_size'])==p['parsed']
 source=next(r for r in rows if r['source_id']==p['source_id']);assert source['instruction'] in p['prompt'];assert p['image_sha256']==source['screenshot']['sha256']
queue=json.loads((BASE/'runs/relations_v1/human_review/label_studio_tasks.json').read_text());assert all(set(t)=={'data'} and set(t['data'])=={'source_id','image','instruction','image_sha256','instruction_sha256'} for t in queue)
log('3/4 verify all protected source/checkpoint/report files unchanged')
protected=json.loads((BASE/'inventory/preservation.json').read_text())
for p,h in protected.items():assert sha(ROOT/p)==h,p
# Compare annotation objects to the last known backup, ignoring only project8 form headings.
previous=ROOT/'experiments/remote_a100/project8-reconciliation-20261115T161123Z/private/before.sqlite3';live=ROOT/'experiments/remote_a100/runtime/review/state/label-studio/label_studio.sqlite3';dbcheck={}
if previous.exists() and live.exists():
 a=sqlite3.connect(f'file:{previous}?mode=ro',uri=True);b=sqlite3.connect(f'file:{live}?mode=ro',uri=True)
 for table in ['task','task_completion','tasks_annotationdraft','prediction']:
  old=a.execute(f'select * from {table} order by id').fetchall();new=b.execute(f'select * from {table} order by id').fetchall();dbcheck[table]={'rows':len(new),'same_as_prior_reconciliation_backup':old==new,'current_sha256':digest(new)}
 a.close();b.close()
log('4/4 seal verification receipt; no pilot or model-performance evaluation')
r={'created_at':now(),'verified_manifests':verified,'array_shapes':shapes,'protected_files_unchanged':len(protected),'label_studio_readonly_comparison':dbcheck,'annotation_api_writes':0,'source_and_machine_authorities_separate':True,'official_test_excluded':True,'training_executed':False,'sealed_pilot_evaluated':False,'known_limitations':['no semantic accuracy labels for machine candidates','no source training/validation pool','near-duplicate matching heuristic, not exhaustive','only four GPUs visible','personal quota unavailable','teacher attempt1 lost unpersisted outputs before logging fix; failure preserved']};save(O/'verification.json',r);seal(O,{'kind':'infrastructure-verification-v1','result':r});log('Verified '+str(len(protected))+' protected files')
