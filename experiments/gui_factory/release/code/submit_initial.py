from common import *
from jobs import submit
cpu=str(ROOT/'experiments/remote_a100/runtime/review-env/bin/python');gpu=str(ROOT/'experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python')
for spec in [
 {'id':'00_ingestion_v2','class':'factory','argv':[cpu,'-u',str(BASE/'scripts/build_data_v2.py')],'gpu':False,'artifact':'experiments/gui_factory/datasets/unified_v2/manifest.json','dependencies':[],'timeout_seconds':300},
 {'id':'01_embeddings_v1','class':'embeddings','argv':[gpu,'-u',str(BASE/'scripts/embeddings.py')],'gpu':True,'estimated_memory_gib':16,'estimated_runtime_minutes':10,'artifact':'experiments/gui_factory/runs/representations_v1/manifest.json','dependencies':['00_ingestion_v2'],'timeout_seconds':1800}]:
 save(BASE/'queue'/f'{spec["id"]}.json',spec);submit(spec)
