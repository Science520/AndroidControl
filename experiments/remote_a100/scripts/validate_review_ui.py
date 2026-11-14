"""Read-only API/form/image checks; never submit human decisions."""
from pathlib import Path
from datetime import datetime,timezone
import json
from xml.etree import ElementTree as ET
import requests
from androidcontrol_annotation.io import Config,file_hash,read_json,write_json
from androidcontrol_annotation.service import api,native_tasks,credentials
from androidcontrol_annotation.pilot_review import fingerprint
ROOT=Path(__file__).resolve().parents[3]
RUN=Path('/tmp/ac_remote_run_path').read_text().strip();RUN=Path(RUN)
cfg=Config(ROOT/'experiments/remote_a100/runtime/review/config.yaml')
meta=read_json(RUN/'review_project.json');pid=meta['project_id']
project=api(cfg).projects.get(id=pid)
root=ET.fromstring(project.label_config)
controls={n.attrib.get('name'):n for n in root.iter() if n.attrib.get('name')}
assert {n.attrib['value'] for n in controls['review_type']}=={'self_review'}
assert {n.attrib['value'] for n in controls['review_decision']}=={'approved','needs_review','needs_context','rejected'}
assert 'source_version_decision' in controls
rows=native_tasks(cfg,pid)
assert len(rows)==20
headers={'Authorization':'Token '+credentials(cfg)['api_key']}
images=[]
import hashlib
for i,t in enumerate(rows,1):
 image=requests.get(cfg.url+t['data']['image'],headers=headers,timeout=30)
 image.raise_for_status()
 gid=t['data']['group_id']
 obs=read_json(cfg.canonical/'observations'/(gid+'.json'))
 assert hashlib.sha256(image.content).hexdigest()==obs['source']['image_sha256']
 images.append({'task_id':t['id'],'sha256':obs['source']['image_sha256'],'http_status':image.status_code})
 print(datetime.now(timezone.utc).isoformat(),f'verified original image {i}/20 task={t["id"]}',flush=True)
assert all(not t['annotations'] for t in rows)
original2=next(t for t in native_tasks(cfg,1) if t['id']==2)
from androidcontrol_annotation.annotations import choice
assert choice(original2['annotations'][0]['result'],'status')=='rejected'
write_json(RUN/'evidence/review_ui_verification.json',{'project_id':pid,'review_tasks':len(rows),'submitted_reviews':0,
 'form_parsed':True,'self_review_only':True,'original_images_verified':images,'task2_source_rejected':True,
 'browser_visual_interaction_tested':False,'checked_at':datetime.now(timezone.utc).isoformat()},immutable=True)
print('API, form and original image checks passed; browser interaction not tested',flush=True)
