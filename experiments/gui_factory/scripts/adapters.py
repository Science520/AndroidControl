"""Source-preserving AndroidControl and AMEX adapters. Null means unavailable."""
import collections,json,math
from pathlib import Path
from PIL import Image
from common import *
def screenshot(p):
 p=Path(p)
 with Image.open(p) as im:w,h=im.size
 return {'path':str(p.relative_to(ROOT)),'sha256':sha(p),'width':w,'height':h,'format':'PNG'}
def validate_row(r):
 required={'dataset_id','source_id','episode_id','step_id','screenshot','instruction','action','next_screenshot','accessibility_tree','app_id','split','source_hash','provenance','license'}
 if not required<=r.keys():raise ValueError('missing common fields')
 if r['split'] not in ['train','validation','test','unassigned']:raise ValueError('unknown split')
 if r['provenance'].get('human_approved') is not False:raise ValueError('source data must not imply project human approval')
 for s in [r['screenshot'],r['next_screenshot']]:
  if s is not None:
   p=ROOT/s['path']
   if sha(p)!=s['sha256'] or list(Image.open(p).size)!=[s['width'],s['height']]:raise ValueError('image binding failure')
 if r['instruction'] is not None and not isinstance(r['instruction'],str):raise ValueError('instruction must be exact string or null')
 return r
def androidcontrol():
 for path in sorted((ROOT/'data/canonical/observations').glob('*.json')):
  o=json.loads(path.read_text());s=o['source'];ref=o['source_reference'];ep=json.loads((ROOT/'data'/ref['context_reference']['episode_manifest']).read_text());idx=ref['context_reference']['observation_index'];following=None
  if idx+1<len(ep['images']):
   q=ROOT/'data/media/images'/(ep['images'][idx+1]['image_sha256']+'.png')
   if q.is_file():following=screenshot(q)
  memberships=[x.split(':',1)[1] for x in s['source_memberships'] if x.startswith('splits.json:')]
  if len(memberships)!=1:raise ValueError('ambiguous official split')
  tree=ref.get('accessibility_reference',{});tree_path=ROOT/'data'/tree['parsed_path'] if tree.get('parsed_path') else None
  yield {'dataset_id':'androidcontrol','source_id':o['group_id'],'episode_id':s['episode_id'],'step_id':s['step_index'],'screenshot':screenshot(ROOT/'data'/s['image_relpath']),'instruction':ref.get('step_instruction_original'),'action':ref.get('action_original'),'next_screenshot':following,'accessibility_tree':{'path':str(tree_path.relative_to(ROOT)),'sha256':sha(tree_path),'kind':'parsed_source_tree'} if tree_path and tree_path.exists() else None,'app_id':None if s['app_or_package']=='unknown' else s['app_or_package'],'split':memberships[0],'source_hash':s['source_checksum']['record_sha256'],'provenance':{'source_path':str(path.relative_to(ROOT)),'source_sha256':sha(path),'source_shard':s['source_shard'],'record_index':s['source_record_index'],'full_shard_verified':s['source_checksum']['full_object_verified'],'annotation_channel':'publisher_human_demonstration','human_approved':False,'coordinate_system':'original_png_pixels','next_state_basis':'consecutive indices in original episode manifest','instruction_scope':'source_step_instruction','goal_original':ref.get('goal_original')},'license':{'declared':'Apache-2.0','source':'https://github.com/google-research/google-research/tree/master/android_control','caveat':'paper datasheet also states noncommercial use; preserve notice and review before redistribution'},'elements':[]}
def amex_sample(directory):
 directory=Path(directory)
 for path in sorted((directory/'sample/instruction_anno').glob('*.json')):
  ep=json.loads(path.read_text());steps=ep['steps']
  for i,s in enumerate(steps):
   img=screenshot(directory/'sample/screenshot'/s['image_path']);assert s['device_dim']==[img['width'],img['height']]
   anno=directory/'sample/element_anno'/('element_anno_'+s['image_path'].replace('.png','.json'));el=json.loads(anno.read_text()) if anno.exists() else {};next_state=None
   if i+1<len(steps) and steps[i+1]['step_id']==s['step_id']+1:next_state=screenshot(directory/'sample/screenshot'/steps[i+1]['image_path'])
   # Retain all source semantics, including sentinels, terminal status and gestures.
   action={k:v for k,v in s.items() if k not in ['step_id','image_path','package_name','device_dim']}
   yield {'dataset_id':'amex','source_id':'amex:'+ep['episode_id']+':'+str(s['step_id']),'episode_id':ep['episode_id'],'step_id':s['step_id'],'screenshot':img,'instruction':ep['instruction'],'action':action,'next_screenshot':next_state,'accessibility_tree':None,'app_id':s.get('package_name'),'split':'unassigned','source_hash':sha(path),'provenance':{'source_path':str(path.relative_to(ROOT)),'source_sha256':sha(path),'revision':directory.name,'annotation_channel':'publisher_multi_annotation; source need_human_check is not local approval','human_approved':False,'coordinate_system':'original_png_pixels','next_state_basis':'consecutive source step_ids; final next state unavailable','instruction_scope':'episode_goal','element_source_path':str(anno.relative_to(ROOT)) if anno.exists() else None,'element_source_sha256':sha(anno) if anno.exists() else None},'license':{'declared':'CC-BY-4.0','source':'https://huggingface.co/datasets/Yuxiang007/AMEX','attribution':'Chai et al., AMEX: Android Multi-annotation Expo Dataset for Mobile GUI Agents, 2024'},'elements':el.get('clickable_elements',[])}

def unigui_sample(directory):
 directory=Path(directory);selected=json.loads((directory/'selected_episodes.json').read_text())
 for selected_ep in selected:
  path=directory/selected_ep['task_path'];ep=json.loads(path.read_text());steps=ep['data']
  for i,s in enumerate(steps):
   img=screenshot(path.parent/s['screenshot']);following=None
   if i+1<len(steps) and steps[i+1]['step']==s['step']+1:following=screenshot(path.parent/steps[i+1]['screenshot'])
   yield {'dataset_id':'unigui_openmobile','source_id':'unigui:'+str(ep.get('episode_id',path.parent.name))+':'+str(s['step']),'episode_id':str(ep.get('episode_id',path.parent.name)),'step_id':s['step'],'screenshot':img,'instruction':s.get('query',ep.get('query')),'action':s.get('plan'),'next_screenshot':following,'accessibility_tree':None,'app_id':ep.get('app_package') or ep.get('app'),'split':'unassigned','source_hash':sha(path),'provenance':{'source_path':str(path.relative_to(ROOT)),'source_sha256':sha(path),'revision':directory.name,'annotation_channel':'publisher_machine_generated_teacher_rollout','human_approved':False,'coordinate_system':'normalized_0_1000_as_declared_by_publisher; raw plan preserved','next_state_basis':'consecutive source step numbers','instruction_scope':'source query; no thought/action/explanation exposed to encoder text','original_action_description':s.get('action')},'license':{'declared':'Apache-2.0','source':'https://huggingface.co/datasets/UI-MOPD/Uni-GUI-OpenMobile','attribution':'Lian et al., UI-MOPD, 2026'},'elements':[]}
