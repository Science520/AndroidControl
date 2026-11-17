from pathlib import Path
import json,hashlib,requests,subprocess,datetime
R=Path(__file__).resolve().parent;ROOT=Path.cwd()
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
assert (R/'run.exit').read_text().strip()==(R/'score.exit').read_text().strip()=='0'
a=json.loads((R/'review_validation.json').read_text());s=requests.Session();s.headers['Authorization']='Token '+json.loads((ROOT/'experiments/remote_a100/runtime/review/state/credentials.json').read_text())['api_key']
original_tasks={t['id']:t for t in json.loads((R/'private/submitted_tasks.json').read_text())}
for row in a['audit']:
 r=s.get(f'http://127.0.0.1:8080/api/tasks/{row["task_id"]}/',timeout=60);r.raise_for_status();t=r.json();annotation=next(x for x in t['annotations'] if x['id']==row['annotation_id']);original_annotation=next(x for x in original_tasks[row['task_id']]['annotations'] if x['id']==row['annotation_id']);assert {k:v for k,v in annotation.items() if k!='created_ago'}=={k:v for k,v in original_annotation.items() if k!='created_ago'}
for p in map(json.loads,(R/'model_inputs.jsonl').read_text().splitlines()):assert sha(R/p['image'])==p['image_sha256']
gpus=subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv'],text=True);apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv'],text=True);assert 'GPU-85ad0f3d-6017-50ba-720c-e4016c54ae3b' not in apps
(R/'gpu_final.csv').write_text(gpus);(R/'gpu_processes_final.csv').write_text(apps)
(R/'final_validation.json').write_text(json.dumps({'timestamp':datetime.datetime.now(datetime.timezone.utc).isoformat(),'annotations_unchanged_after_inference':10,'comparison_excludes_only_volatile_display_field':'created_ago; original failed full-object check preserved in seal.log','image_hashes_verified':10,'gpu0_contexts_released':True,'figure_inspected_by_assistant':'overview.png inspected; ten correctly matched original screenshots and green human boxes, INVALID labels, no inferred model points','human_model_output_inspection':'not yet performed','protocol_status':'failed strict output format on all ten responses'},indent=2)+'\n')
# Logs for this final sealing step are excluded because the shell writes their exit line afterward.
files=[{'path':str(p.relative_to(R)),'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(R.rglob('*')) if p.is_file() and p.name not in ['artifact_manifest.json','seal_v2.log','seal_v2.exit']]
(R/'artifact_manifest.json').write_text(json.dumps({'files':files,'excluded':['artifact_manifest.json','logs/seal_v2.log','seal_v2.exit']},indent=2)+'\n')
for f in files:assert sha(R/f['path'])==f['sha256']
print('Verified',len(files),'artifact hashes; ten human annotations unchanged; GPU0 context released.',flush=True)
