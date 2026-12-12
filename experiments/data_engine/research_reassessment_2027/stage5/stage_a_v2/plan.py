import sys,json,hashlib,os
from pathlib import Path
p=Path(__file__).resolve().parent
root=p.parents[4]
rr=p.parents[1]
py=root/'experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python'
assert py.exists()
paths=[p/'infer.py',p/'manifest.json',p/'cases.jsonl',p/'key.jsonl',rr/'stage3/dose_response/ctx_common.py',rr/'lora/train_masked.py',rr/'cross_condition/interventions.py',p.parent/'math_discovery/FORMULA_DISCOVERY_REPORT.md']
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
seal={str(x.relative_to(root)):sha(x) for x in paths}
assert list(seal.values())[-1]==json.load((p/'manifest.json').open())['design']
env=dict(PYTHONPATH=str(root/'experiments/gui_factory/learning-20261117-v2/deps'),HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',TOKENIZERS_PARALLELISM='false')
jobs=[dict(name='inference_'+j,argv=[str(py),'-u',str(p/'infer.py'),j],env=env,cwd=str(root),memory_gib=40,timeout_seconds=4800) for j in [*map(str,range(15)),'base']]
for n,d in [('seal',seal),('spec',dict(allowed_gpu_indices=[0,1,2,3],max_parallel=4,sample_seconds=5,lease_timeout_seconds=36000,jobs=jobs))]:
 path=p/(n+'.json')
 if path.exists():assert json.loads(path.read_text())==d
 else:path.open('x').write(json.dumps(d,indent=2))
 print(path,sha(path))
