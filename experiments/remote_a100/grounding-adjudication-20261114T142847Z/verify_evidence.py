"""Read-only source verification; all outputs confined to this adjudication directory."""
import datetime, hashlib, importlib.util, json, math, os, shutil, sys
from pathlib import Path
from PIL import Image
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
sys.path.insert(0,str(ROOT/'src'))
from androidcontrol_annotation.sources import decode
from androidcontrol_annotation.prepare import parse_tree
E=ROOT/'experiments/remote_a100/native-eval-20261114T112308Z'
A=ROOT/'experiments/remote_a100/native-parser-audit-20261114T113243Z'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(name,obj): (OUT/name).write_text(json.dumps(obj,indent=2)+'\n')
def log(s):print(datetime.datetime.now(datetime.timezone.utc).isoformat(),s,flush=True)
def jl(p):return [json.loads(s) for s in p.read_text().splitlines()]
def inside(p,b):return b[0]<=p[0]<=b[2] and b[1]<=p[1]<=b[3]
def bounds(n):return [n['bounds_in_screen'][k] for k in ('left','top','right','bottom')]
log('Stage 1: hash all files in both previous runs')
baseline={str(p.relative_to(ROOT)):sha(p) for d in (E,A) for p in d.rglob('*') if p.is_file()}
save('source_hashes_before.json',baseline)
seal_checks=[]
for d in (E,A):
 m=json.loads((d/'artifact_manifest.json').read_text())
 for f in m['files']:
  assert sha(d/f['path'])==f['sha256'],f
 seal_checks.append({'run':d.name,'sealed_files_verified':len(m['files'])})
log(f'Stage 1 complete: {len(baseline)} prior files hashed; historical manifests verified')
spec=importlib.util.spec_from_file_location('saved_v2',A/'parser_v2.py');v2=importlib.util.module_from_spec(spec);spec.loader.exec_module(v2)
inputs={r['example_id']:r for r in jl(E/'model_inputs.jsonl')};pred={r['example_id']:r for r in jl(E/'predictions.jsonl')};audit={r['example_id']:r for r in jl(A/'parser_audit.jsonl')}
annotations={r['id']:r for r in json.loads((E/'private/submitted_tasks.json').read_text())}
review={r['task_id']:r for r in json.loads((E/'review_validation.json').read_text())['audit']}
(OUT/'screenshots').mkdir(exist_ok=True);(OUT/'source_evidence').mkdir(exist_ok=True)
records=[];extra={}
log('Stage 2: verify ten annotations, predictions, original source records, images and trees')
for g in jl(E/'ground_truth.evaluator_only.jsonl'):
 eid=g['example_id'];tid=g['task_id'];i=inputs[eid];p=pred[eid];a=audit[eid]
 ann=annotations[tid]['annotations'][0]
 assert hashlib.sha256(json.dumps(ann,sort_keys=True).encode()).hexdigest()==review[tid]['annotation_sha256']
 rect=next(r for r in ann['result'] if r['from_name']=='target');v=rect['value'];ow,oh=i['original_size']
 box=[v['x']*ow/100,v['y']*oh/100,(v['x']+v['width'])*ow/100,(v['y']+v['height'])*oh/100]
 assert box==g['box']
 assert p['raw_response']==a['raw_text'] and p['processed_size']==a['processed_size']==[672,1484]
 assert p['image_grid_thw']==[1,106,48]
 assert Image.open(E/i['image']).size==(ow,oh)==(1080,2400)
 assert sha(E/i['image'])==i['image_sha256']==p['image_sha256']
 r=v2.audit(p['raw_response'],p['processed_size'],p['original_size'])
 assert r['output_valid'] and r['original_point']==a['original_point']
 xy=json.loads(p['raw_response'].strip()[8:-3].strip())['point_2d']
 assert xy==r['parsed_json']['point_2d']
 point=[xy[0]*ow/672,xy[1]*oh/1484];assert point==r['original_point']
 obs_path=ROOT/'data/canonical/observations'/f'{eid}.json';o=json.loads(obs_path.read_text())
 ep_path=ROOT/'data'/o['source_reference']['context_reference']['episode_manifest'];ep=json.loads(ep_path.read_text());rp=ROOT/'data'/ep['raw_record_path']
 assert sha(rp)==ep['record_sha256']==o['source']['source_checksum']['record_sha256']
 f,_=decode(rp.read_bytes());idx=o['source']['step_index']
 assert str(f['episode_id'][0])==g['episode_id']
 assert f['step_instructions'][idx].decode()==i['instruction']==o['source_reference']['step_instruction_original']
 tree_path=ROOT/'data'/o['source_reference']['accessibility_reference']['raw_path'];parsed_path=ROOT/'data'/o['source_reference']['accessibility_reference']['parsed_path']
 assert f['accessibility_trees'][idx]==tree_path.read_bytes()
 tree=parse_tree(tree_path.read_bytes(),g['episode_id'],idx);assert tree==json.loads(parsed_path.read_text())
 # Compare decoded pixel contents: upstream may use a different lossless PNG encoding.
 import io
 with Image.open(io.BytesIO(f['screenshots'][idx])) as source_im,Image.open(E/i['image']) as saved_im:
  assert source_im.convert('RGB').tobytes()==saved_im.convert('RGB').tobytes()
 for path in (obs_path,ep_path,rp,tree_path,parsed_path):extra[str(path.relative_to(ROOT))]=sha(path)
 shutil.copyfile(E/i['image'],OUT/'screenshots'/f'task-{tid}.png')
 nodes=[n for n in tree['nodes'] if inside(point,bounds(n))]
 rec={**g,'instruction':i['instruction'],'original_size':p['original_size'],'processed_size':p['processed_size'],'image_grid_thw':p['image_grid_thw'],'processor_point':xy,'original_point':point,'raw_response':p['raw_response'],'hit':inside(point,box),'image_sha256':i['image_sha256'],'annotation_hash_verified':True,'source_record_verified':True,'no_coordinate_repair_or_clamping':True,'source_action':json.loads(f['actions'][idx]),'point_containing_nodes':nodes}
 records.append(rec)
 if tid in (58,61,62):
  save(f'source_evidence/task-{tid}-tree.json',tree)
  shutil.copyfile(tree_path,OUT/'source_evidence'/f'task-{tid}-tree.pb')
  shutil.copyfile(obs_path,OUT/'source_evidence'/f'task-{tid}-observation.json')
 if tid==62:
  subset=[n for n in tree['nodes'] if n['window_id']==600 and n['unique_id'] in (58,71,72,73)]
  save('task62_independent_nodes.json',subset)
  next_tree=parse_tree(f['accessibility_trees'][idx+1],g['episode_id'],idx+1)
  save('source_evidence/task-62-next-tree.json',next_tree)
  (OUT/'source_evidence/task-62-next-screenshot.png').write_bytes(f['screenshots'][idx+1])
  save('task62_source_sequence.json',{'episode':g['episode_id'],'step':idx,'action':json.loads(f['actions'][idx]),'next_instruction':f['step_instructions'][idx+1].decode(),'next_checkbox_nodes':[n for n in next_tree['nodes'] if n['class_name']=='android.widget.CheckBox']})
 log(f'Task {tid}: source/annotation/raw/geometry verified; hit={rec["hit"]}; point={point}')
assert sum(r['hit'] for r in records)==7
save('all_examples.json',records);save('additional_source_hashes.json',extra)
save('verification_results.json',{'prior_manifests':seal_checks,'examples':10,'valid_outputs':10,'exact_box_hits':7,'source_records_verified':10,'human_annotations_verified':10,'inference_run':False,'gpu_used':False,'coordinate_repairs':0,'clamped_points':0,'replay_performed':False})
log('Stage 3: confirm preservation')
assert all(sha(ROOT/p)==h for p,h in {**baseline,**extra}.items())
save('source_unchanged_verification.json',{'unchanged':True,'previous_run_files':len(baseline),'additional_source_files':len(extra),'verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat()})
log('Complete: all source hashes unchanged; 10 valid, 7 exact-box hits; no inference or GPU access')
