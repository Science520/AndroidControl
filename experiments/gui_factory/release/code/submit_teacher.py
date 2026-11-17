from common import *
from jobs import submit
spec={'id':'02_teacher_v1','class':'teacher','argv':[str(ROOT/'experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python'),'-u',str(BASE/'scripts/teacher.py')],'gpu':True,'estimated_memory_gib':20,'estimated_runtime_minutes':10,'artifact':'experiments/gui_factory/runs/teacher_v1/manifest.json','dependencies':['01_embeddings_v1'],'timeout_seconds':1800};save(BASE/'queue'/f'{spec["id"]}.json',spec);submit(spec)
