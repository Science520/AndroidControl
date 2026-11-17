import os,json,hashlib,shutil,datetime,csv,sqlite3,subprocess
from pathlib import Path
from collections import Counter
from PIL import Image
import torch
from transformers import AutoProcessor
from transformers.models.qwen2_vl.image_processing_qwen2_vl import smart_resize
from native_protocol import parse,PROMPT,VERSION
R=Path(__file__).resolve().parent; ROOT=Path.cwd(); BASE=ROOT/'experiments/remote_a100'
def log(s): print(datetime.datetime.now(datetime.timezone.utc).isoformat(),s,flush=True)
def sha(p): return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def save(p,obj): p.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
log('Stage 1 preserve previous diagnostic')
old=BASE/'grounding-diagnostic-20261114T091006Z'
shutil.copytree(old,R/'previous_diagnostic')
preserved=[]
for p in sorted(old.rglob('*')):
    if p.is_file():
        q=R/'previous_diagnostic'/p.relative_to(old); assert sha(p)==sha(q)
        preserved.append({'path':str(p.relative_to(old)),'sha256':sha(p)})
save(R/'preservation_manifest.json',preserved)
log(f'Preserved and verified {len(preserved)} prior files')
log('Stage 2 review inventory and deterministic independent candidate selection')
con=sqlite3.connect(f'file:{BASE}/runtime/review/state/label-studio/label_studio.sqlite3?mode=ro',uri=True)
rows=con.execute('select p.id,p.title,count(distinct t.id),count(a.id) from project p left join task t on t.project_id=p.id left join task_completion a on a.task_id=t.id group by p.id').fetchall(); con.close()
save(R/'review_inventory.json',{'projects':rows,'independent_reviewed_real_examples_found':0})
cs=[json.loads(x) for x in (ROOT/'data/canonical/candidates.jsonl').read_text().splitlines()]
pilot=[x for x in cs if x['protocol_pilot']]; episodes={x['episode_id'] for x in pilot}; clusters={x['duplicate_cluster_id'] for x in pilot}
selected=[]; used_e=set(); used_h=set(); tasks=[]
review=R/'human_review'; (review/'screenshots').mkdir(parents=True)
for c in sorted(cs,key=lambda x:x['group_id']):
    if c['protocol_pilot'] or c['episode_id'] in episodes or c['duplicate_cluster_id'] in clusters or c['episode_id'] in used_e or c['exact_train_test_conflict']: continue
    op=ROOT/'data/canonical/observations'/f"{c['group_id']}.json"; o=json.loads(op.read_text()); s=o['source']; instruction=o['source_reference']['step_instruction_original']
    if not instruction or s['image_sha256'] in used_h: continue
    ip=ROOT/'data'/s['image_relpath']; assert sha(ip)==s['image_sha256']; size=Image.open(ip).size; assert list(size)==[s['width'],s['height']]
    name=f"{c['group_id']}.png"; shutil.copy2(ip,review/'screenshots'/name)
    item={'example_id':c['group_id'],'episode_id':c['episode_id'],'image_sha256':sha(ip),'image':str((review/'screenshots'/name).relative_to(R)),'original_size':list(size),'instruction':instruction,'instruction_sha256':hashlib.sha256(instruction.encode()).hexdigest(),'source_observation_sha256':sha(op),'source_observation_path':str(op.relative_to(ROOT)),'app_or_package':s['app_or_package'],'review_status':'pending','target_box':None,'contrast_type':'pending_human_review'}
    selected.append(item); used_e.add(c['episode_id']); used_h.add(s['image_sha256'])
    tasks.append({'data':{'example_id':c['group_id'],'image':'/data/local-files/?d='+s['image_relpath'].removeprefix('media/'),'instruction':instruction,'image_sha256':sha(ip)}})
    if len(selected)==10: break
assert len(selected)==10, f'Only {len(selected)} independent candidates'
save(review/'label_studio_tasks.json',tasks)
(review/'label_config.xml').write_text('''<View><Header value="Independent development review — no model predictions"/><Text name="instruction" value="$instruction"/><Image name="image" value="$image"/><RectangleLabels name="target" toName="image"><Label value="target"/></RectangleLabels><Choices name="decision" toName="image" choice="single" required="true"><Choice value="approved"/><Choice value="rejected"/><Choice value="needs_context"/></Choices><Choices name="contrast" toName="image" choice="single" required="true"><Choice value="object"/><Choice value="function"/><Choice value="attribute"/><Choice value="spatial"/><Choice value="condition"/><Choice value="other_or_not_applicable"/></Choices><TextArea name="notes" toName="image"/></View>''')
(review/'README.md').write_text('''# Separate development review\n\nCreate a NEW Label Studio project, apply label_config.xml, then import label_studio_tasks.json. Existing remote local-file serving resolves the original screenshots. Do not import into Projects 1–6. This package has not been imported automatically and has no submitted reviews.\n\nFor each screenshot, assess the exact current instruction without a source action/tree or predictions. Draw exactly one tight target rectangle if unambiguous, explicitly approve or reject/needs_context, and classify the contrast (other/not applicable is allowed). Reject ambiguous/nonvisible targets; do not guess. Submit with your normal reviewer identity. Export JSON including submissions, annotator identity and timestamps for validation. Review consistency and image/instruction hashes must pass before any inference. Rectangle percentages must be converted with the original image dimensions; no automatic approvals.\n\nThese are ten real source candidates from ten episodes excluded from ALL twenty pilot episodes/duplicate clusters. Selection was sorted by group ID, one per episode, without predictions or target labels. App identities are mostly unknown: app and contrast diversity are not established. If coverage is inadequate, collect further reviewed examples. The original synthetic OPEN/SAVE fixtures are excluded.\n''')
log('Selected 10 pending candidates from 10 nonpilot episodes; zero eligible reviewed examples')
log('Stage 3 local native processor and frozen protocol CPU validation')
revision='66285546d2b821cf421d4f5eb2576359d3770cd3'; model=BASE/'runtime/models/qwen25_vl_3b'/revision
processor=AutoProcessor.from_pretrained(model,local_files_only=True,trust_remote_code=False,min_pixels=256*28*28,max_pixels=1280*28*28,use_fast=False)
save(R/'processor_configuration.json',processor.image_processor.to_dict())
source=Path(__import__('transformers.models.qwen2_vl.image_processing_qwen2_vl',fromlist=['x']).__file__); shutil.copy2(source,R/'inspected_image_processing_qwen2_vl.py')
(R/'prompt_template.txt').write_text(PROMPT)
config={'protocol_version':VERSION,'parser_sha256':sha(R/'native_protocol.py'),'prompt_template_sha256':sha(R/'prompt_template.txt'),'model_revision':revision,'transformers_version':__import__('transformers').__version__,'torch_version':torch.__version__,'coordinate_convention':'continuous absolute processed-image pixels; top-left origin; 0<=x<width,0<=y<height','min_pixels':256*28*28,'max_pixels':1280*28*28,'do_sample':False,'num_beams':1,'max_new_tokens':128,'seed':13,'dtype':'bfloat16','attention':'sdpa','status':'frozen candidate; generation unvalidated'}
save(R/'frozen_protocol.json',config)
for i,row in enumerate(selected):
    im=Image.open(R/row['image']).convert('RGB'); image_meta=processor.image_processor(images=[im],return_tensors='pt'); grid=image_meta['image_grid_thw'][0].tolist(); p=processor.image_processor.patch_size; width,height=int(grid[2]*p),int(grid[1]*p)
    prompt=PROMPT.format(instruction=row['instruction'],width=width,height=height)
    chat=processor.apply_chat_template([{'role':'user','content':[{'type':'image'},{'type':'text','text':prompt}]}],tokenize=False,add_generation_prompt=True)
    inputs=processor(text=[chat],images=[im],return_tensors='pt')
    assert inputs['image_grid_thw'][0].tolist()==grid
    row.update(processed_size=[width,height],image_grid_thw=grid,input_shapes={k:list(v.shape) for k,v in inputs.items()},rendered_prompt_sha256=hashlib.sha256(chat.encode()).hexdigest())
    (review/f"{row['example_id']}.prompt.txt").write_text(chat)
    log(f'CPU preprocessing {i+1}/10: {im.size} -> {(width,height)}, grid={grid}')
manifest={'status':'awaiting_independent_human_review','eligible_reviewed_examples':0,'pending_candidates':10,'distinct_episodes':10,'excluded_pilot_groups':len(pilot),'excluded_pilot_episodes':len(episodes),'selection_rule':'sorted group ID; exclude all pilot episodes and duplicate clusters; unique episode and screenshot; no predictions used','examples':selected}
save(R/'development_dataset_manifest.json',manifest)
# Round-trip tests use analytic synthetic landmarks; not model predictions or benchmark targets.
checks=[]
for ow,oh in [(560,840),(1080,2400),(2400,1080),(301,499),(84,112)]:
    im=Image.new('RGB',(ow,oh),'white'); inputs=processor.image_processor(images=[im],return_tensors='pt'); grid=inputs['image_grid_thw'][0].tolist(); pw,ph=grid[2]*14,grid[1]*14
    h,w=smart_resize(oh,ow,factor=28,min_pixels=256*28*28,max_pixels=1280*28*28); assert (pw,ph)==(w,h)
    for fx,fy in [(0,0),(.25,.75),(.5,.5),(.999,.999)]:
        result=parse(json.dumps({'point_2d':[fx*pw,fy*ph]}),(pw,ph),(ow,oh))['original_point']; assert abs(result[0]-fx*ow)<1e-9 and abs(result[1]-fy*oh)<1e-9
    checks.append({'original_size':[ow,oh],'processed_size':[pw,ph],'grid':grid,'landmarks_passed':4})
invalid=['{}','{"point_2d":[true,2]}','{"point_2d":[1,2]}.','{"point_2d":[NaN,2]}','{"point_2d":[1,2],"extra":0}','{"point_2d":[1,2],"point_2d":[3,4]}','{"point_2d":[-1,2]}','{"point_2d":[560,2]}','{"point_2d":[2,840]}','{"point_2d":[1]}','```json\n{"point_2d":[1,2]}\n```']
for raw in invalid:
    try: parse(raw,(560,840),(560,840))
    except (ValueError,TypeError): pass
    else: raise AssertionError(raw)
assert not torch.cuda.is_initialized()
save(R/'cpu_validation.json',{'synthetic_transform_tests':checks,'roundtrip_landmarks_passed':20,'invalid_outputs_rejected':len(invalid),'cuda_initialized':False,'full_model_loaded':False})
log('CPU validation passed: 20 landmarks, 11 invalid-output rejections; no CUDA initialized')
(R/'predictions.jsonl').write_text('')
with (R/'per_example_results.csv').open('w') as f:
    writer=csv.writer(f); writer.writerow(['example_id','review_status','evaluation_status','json_valid','coordinate_valid','hit','distance_pixels','latency_seconds','peak_gpu_memory_bytes'])
    for row in selected: writer.writerow([row['example_id'],'pending','not_run']+['']*6)
save(R/'metrics.json',{'status':'not_run_pending_human_review','evaluated_examples':0,'eligible_reviewed_examples':0,'json_validity':None,'coordinate_validity':None,'target_hit_rate':None,'point_to_target_distance':None,'latency_seconds':None,'peak_gpu_memory_bytes':None,'full_pilot_ready':False})
(R/'grounding_overlays').mkdir(); (R/'grounding_overlays/README.md').write_text('No prediction overlays: independently reviewed targets and model predictions do not yet exist. Original copied screenshots are in ../human_review/screenshots/. Do not draw invented targets.\n')
subprocess.run(['nvidia-smi','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv'],stdout=(R/'gpu_after.csv').open('w'),check=True)
log('Preparation complete; human review gate remains closed; no inference or process signals')
