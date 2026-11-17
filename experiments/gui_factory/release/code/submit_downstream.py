from common import *
from jobs import submit
cpu=str(ROOT/'experiments/remote_a100/runtime/review-env/bin/python');sklearn='/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/anaconda3/bin/python'
for spec in [
 {'id':'03_relations_v1','class':'relations','argv':[sklearn,'-u',str(BASE/'scripts/relations.py')],'gpu':False,'artifact':'experiments/gui_factory/runs/relations_v1/manifest.json','dependencies':['01_embeddings_v1','02_teacher_v1'],'timeout_seconds':600},
 {'id':'04_training_readiness_v1','class':'training','argv':[cpu,'-u',str(BASE/'scripts/training_plan.py')],'gpu':False,'artifact':'experiments/gui_factory/runs/training_readiness_v1/manifest.json','dependencies':['03_relations_v1'],'timeout_seconds':300}]:
 save(BASE/'queue'/f'{spec["id"]}.json',spec);submit(spec)
