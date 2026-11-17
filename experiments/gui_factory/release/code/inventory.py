import collections,json,os,shutil,subprocess,sys,time
from pathlib import Path
from common import *
O=BASE/'inventory';O.mkdir(exist_ok=True)
def cmd(args,timeout=60):
 try:
  p=subprocess.run(args,text=True,capture_output=True,timeout=timeout);return {'argv':args,'code':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
 except Exception as e:return {'argv':args,'error':str(e)}
log('1/5 GPU, process, storage and quota inventory')
commands=[['hostname'],['nvidia-smi','--query-gpu=index,uuid,name,memory.total,memory.used,utilization.gpu','--format=csv'],['nvidia-smi','--query-compute-apps=gpu_uuid,pid,process_name,used_gpu_memory','--format=csv'],['ps','-eo','pid,ppid,user,comm,args'],['df','-B1',str(ROOT)],['df','-i',str(ROOT)],['quota','-s'],['mmlsquota','-u',os.environ.get('USER','shuhan'),'cpfs01'],['tmux','list-sessions']]
save(O/'environment.json',{'at':now(),'commands':[cmd(c) for c in commands],'quota_verified':False,'cuda_visible_devices':os.environ.get('CUDA_VISIBLE_DEVICES'),'nvidia_visible_devices':os.environ.get('NVIDIA_VISIBLE_DEVICES')})
log('2/5 canonical AndroidControl inventory without reading evaluator labels')
episodes=[json.loads(p.read_text()) for p in (ROOT/'data/canonical/episodes').glob('*.json')];discovery=json.loads((ROOT/'data/raw/discovery.json').read_text());objects=discovery['objects'];available=collections.defaultdict(list)
for e in episodes:available[e['source_shard']].append(e['episode_id'])
raw=[{'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted((ROOT/'data/raw').rglob('*')) if p.is_file()]
save(O/'androidcontrol.json',{'canonical_episode_count':len(episodes),'observation_count':len(list((ROOT/'data/canonical/observations').glob('*.json'))),'available_shards_episodes':dict(available),'raw_files':raw,'remote_objects':[{'name':o['name'],'bytes':int(o['size']),'generation':o['generation']} for o in objects],'uncollected_shards':[o['name'] for o in objects if 'android_control-' in o['name'] and 'gs://gresearch/'+o['name'] not in available],'full_dataset':False})
log('3/5 local model receipt verification and Python versions')
receipt=ROOT/'experiments/remote_a100/run-20261114T052637Z-499086/verified_model_receipt.json';r=json.loads(receipt.read_text());model=ROOT/'experiments/remote_a100/runtime/models/qwen25_vl_3b'/r['revision']
for f in r['files']:assert sha(model/f['path'])==f['sha256'],f['path']
save(BASE/'registry/encoders.json',{'created_at':now(),'encoders':[{'id':'qwen25-vl3b-frozen-v1','path':str(model),'revision':r['revision'],'files':r['files'],'weight_verification':'SHA256 matches existing verified receipt','downloaded':False,'use':'native vision features and text-only last-hidden-state pooling; not a calibrated contrastive encoder'}]})
envs=[]
for p in [ROOT/'.venv/bin/python',ROOT/'experiments/remote_a100/runtime/review-env/bin/python',ROOT/'experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python',Path('/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/anaconda3/bin/python')]:
 if p.exists():envs.append(cmd([str(p),'-c','import sys,importlib.util,json; print(json.dumps({"version":sys.version,"packages":{m:bool(importlib.util.find_spec(m)) for m in ["torch","transformers","numpy","sklearn","pyarrow","requests","PIL","jsonschema"]}}))']))
save(O/'python_environments.json',envs)
log('4/5 source and historical artifact preservation fingerprints (no modifications)')
protected={}
for base in [ROOT/'data',ROOT/'checkpoints',ROOT/'exports']:
 for p in base.rglob('*'):
  if p.is_file():protected[str(p.relative_to(ROOT))]=sha(p)
for p in (ROOT/'experiments/remote_a100').rglob('artifact_manifest.json'):
 protected[str(p.relative_to(ROOT))]=sha(p)
# Preserve historical reports and checkpoint files; do not import their labels.
for pattern in ['**/*.md','**/checkpoint/*.json']:
 for p in (ROOT/'experiments/remote_a100').glob(pattern):
  if p.is_file() and '/venv/' not in str(p) and '/runtime/' not in str(p):protected[str(p.relative_to(ROOT))]=sha(p)
save(O/'preservation.json',protected)
log('5/5 bounded filesystem accounting')
save(O/'storage_accounting.json',{'at':now(),'workspace':cmd(['du','-sx','-B1',str(ROOT.parent)],120),'data':cmd(['du','-sx','-B1',str(ROOT/'data')]),'models':cmd(['du','-sx','-B1',str(model)]),'other_local_roots':[str(p) for p in ROOT.parent.parent.iterdir() if p.is_dir()],'scope':'workspace fully inventoried; other project trees listed only, not exhaustively scanned for data or weights','large_download_gate':'blocked until personal quota verified; pilot bounded to 128 MiB new remote source data, 2 GiB derived artifacts'})
log(f'Inventory complete: {len(episodes)} canonical episodes, {len(protected)} protected files')
