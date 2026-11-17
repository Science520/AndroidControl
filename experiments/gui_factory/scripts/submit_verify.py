from common import *
from jobs import submit
spec={'id':'05_verification_v1','class':'evaluation','argv':[str(ROOT/'experiments/remote_a100/runtime/review-env/bin/python'),'-u',str(BASE/'scripts/verify_factory.py')],'gpu':False,'artifact':'experiments/gui_factory/runs/verification_v1/manifest.json','dependencies':['04_training_readiness_v1'],'timeout_seconds':600};save(BASE/'queue'/f'{spec["id"]}.json',spec);submit(spec)
