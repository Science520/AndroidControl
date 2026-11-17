"""CPU-only preparation; no model, inference, GPU or annotation mutations."""
import datetime, hashlib, io, json, os, shutil, sys
from pathlib import Path
from collections import Counter
from PIL import Image
OUT=Path(__file__).resolve().parent; ROOT=OUT.parents[2]; BASE=OUT.parent
sys.path.insert(0,str(ROOT/'src'))
from androidcontrol_annotation.sources import decode
from androidcontrol_annotation.prepare import parse_tree

def log(s):print(datetime.datetime.now(datetime.timezone.utc).isoformat(),s,flush=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(n,x): (OUT/n).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def jl(p):return [json.loads(x) for x in p.read_text().splitlines()]
for folder in ['frozen','private','human_review/screenshots','previous_misses','logs']:(OUT/folder).mkdir(parents=True,exist_ok=True)
os.chmod(OUT/'private',0o700)
log('Stage 1: hash immutable historical evidence and copy frozen protocol inputs')
oldnames=['native-eval-20261114T112308Z','native-parser-audit-20261114T113243Z','grounding-adjudication-20261114T124723Z','grounding-adjudication-20261114T142847Z','grounding-diagnostic-20261114T091006Z','native-grounding-20261114T092631Z']
baseline={str(p.relative_to(ROOT)):sha(p) for n in oldnames for p in sorted((BASE/n).rglob('*')) if p.is_file()}
save('historical_hashes_before.json',baseline)
E=BASE/oldnames[0]; A=BASE/oldnames[1]; J=BASE/oldnames[3]
for n in ['frozen_protocol.json','processor_configuration.json','prompt_template.txt','model_verification.json','native_protocol.py','infer.py']:
 shutil.copyfile(E/n,OUT/'frozen'/n)
for n in ['parser_v2.py','protocol_v2.json']:shutil.copyfile(A/n,OUT/'frozen'/n)
for source,name in [(E/'private/submitted_tasks.json','previous_ten_submitted_tasks.json'),(E/'review_validation.json','previous_review_validation.json'),(E/'predictions.jsonl','previous_raw_predictions.jsonl'),(E/'ground_truth.evaluator_only.jsonl','previous_ground_truth.jsonl'),(A/'metrics.json','previous_v2_metrics.json')]:
 shutil.copyfile(source,OUT/'private'/name);os.chmod(OUT/'private'/name,0o600)
pin=json.loads((A/'protocol_v2.json').read_text());assert sha(OUT/'frozen/parser_v2.py')==pin['parser_sha256']
weights=json.loads((E/'model_verification.json').read_text())
save('freeze_receipt.json',{'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'historical_files':len(baseline),'historical_result':{'valid':10,'total':10,'exact_box_hits':7},'model_revision':weights['revision'],'model_weight_hashes':[f for f in weights['files'] if f['path'].endswith('.safetensors')],'weight_verification':'Existing verified manifest preserved; no weight load or new download. Rehash required before any later inference.','parser_v2_sha256':pin['parser_sha256'],'prompt_sha256':sha(OUT/'frozen/prompt_template.txt'),'processor_sha256':sha(OUT/'frozen/processor_configuration.json'),'conversion':'x_original=x_processed*original_width/processed_width; y_original=y_processed*original_height/processed_height; no clamp/round/repair','old_examples_inference_forbidden':True})
log(f'Stage 1 complete: {len(baseline)} historical files hashed; model/prompt/parser/settings/annotations/raw outputs frozen')
log('Stage 2: source-only candidate selection, excluding entire prior episodes and their exact-image clusters')
cs=jl(ROOT/'data/canonical/candidates.jsonl'); sg=jl(ROOT/'data/canonical/split_grouping_manifest.jsonl')
old=json.loads((BASE/'native-grounding-20261114T092631Z/development_dataset_manifest.json').read_text())['examples']
pilot=[c for c in cs if c['protocol_pilot']]; pe={c['episode_id'] for c in pilot}; oe={e['episode_id'] for e in old}; excluded_eps=pe|oe
excluded_clusters={c['duplicate_cluster_id'] for c in sg if c['episode_id'] in excluded_eps}
rows=[]; decisions=[]; seen=set(); sources={}; cache={}
for c in sorted(cs,key=lambda c:c['group_id']):
 reasons=[]
 if c['episode_id'] in pe:reasons.append('pilot_episode')
 if c['episode_id'] in oe:reasons.append('previous_development_episode')
 if c['duplicate_cluster_id'] in excluded_clusters:reasons.append('excluded_episode_duplicate_cluster')
 if c['exact_train_test_conflict']:reasons.append('train_test_conflict')
 if reasons:decisions.append({'example_id':c['group_id'],'reasons':reasons});continue
 op=ROOT/'data/canonical/observations'/f"{c['group_id']}.json";o=json.loads(op.read_text());s=o['source'];ref=o['source_reference'];instruction=ref['step_instruction_original']
 if not instruction.strip() or o['is_final_observation'] or o['normalized_action']['action_type']!='click':
  decisions.append({'example_id':c['group_id'],'reasons':['not_nonempty_click_instruction']});continue
 if s['image_sha256'] in seen:decisions.append({'example_id':c['group_id'],'reasons':['duplicate_selected_image']});continue
 ep=ROOT/'data'/ref['context_reference']['episode_manifest'];em=json.loads(ep.read_text());rp=ROOT/'data'/em['raw_record_path'];idx=s['step_index']
 assert sha(rp)==em['record_sha256']==s['source_checksum']['record_sha256']
 if str(rp) not in cache:cache[str(rp)]=decode(rp.read_bytes())[0]
 raw=cache[str(rp)];assert raw['step_instructions'][idx].decode()==instruction
 im=ROOT/'data'/s['image_relpath'];assert sha(im)==s['image_sha256']
 with Image.open(im) as image,Image.open(io.BytesIO(raw['screenshots'][idx])) as original:
  assert image.size==(s['width'],s['height']);assert image.convert('RGB').tobytes()==original.convert('RGB').tobytes()
 tp=ROOT/'data'/ref['accessibility_reference']['raw_path'];assert tp.read_bytes()==raw['accessibility_trees'][idx]
 tree=parse_tree(tp.read_bytes(),c['episode_id'],idx)
 packages=Counter(n['package_name'] for n in tree['nodes'] if n.get('package_name') and not n['package_name'].startswith(('com.android.systemui','com.google.android.inputmethod')))
 package=packages.most_common(1)[0][0] if packages else 'unknown'
 for path in [op,ep,rp,im,tp]:sources[str(path.relative_to(ROOT))]=sha(path)
 dst=OUT/'human_review/screenshots'/f"{c['group_id']}.png";shutil.copyfile(im,dst)
 rows.append({'example_id':c['group_id'],'episode_id':c['episode_id'],'duplicate_cluster_id':c['duplicate_cluster_id'],'instruction':instruction,'instruction_sha256':hashlib.sha256(instruction.encode()).hexdigest(),'image_sha256':s['image_sha256'],'original_size':[s['width'],s['height']],'image':str(dst.relative_to(OUT)),'served_image':'/data/local-files/?d='+s['image_relpath'].removeprefix('media/'),'source_observation_path':str(op.relative_to(ROOT)),'source_observation_sha256':sha(op),'raw_record_path':str(rp.relative_to(ROOT)),'raw_record_sha256':sha(rp),'step_index':idx,'application_package':package,'application_identity_method':'Most frequent non-SystemUI/non-keyboard package in source-verified accessibility tree; no target selection','package_counts':dict(packages),'upstream_full_object_verified':s['source_checksum']['full_object_verified'],'contrast':'pending_human_review','review_decision':'pending','visual_target_region':None,'verified_action_region':[],'interaction_evidence':[],'region_status':None})
 seen.add(s['image_sha256']);decisions.append({'example_id':c['group_id'],'reasons':[],'selected':True})
 log(f'Verified candidate {len(rows)}: {c["group_id"]}, episode {c["episode_id"]}, {package}')
assert len(rows)==20
assert not {r['episode_id'] for r in rows}&excluded_eps
assert not {r['duplicate_cluster_id'] for r in rows}&excluded_clusters
save('candidate_manifest.json',{'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'selection_version':'prospective-source-only-all-eligible-v1','requested_range':[20,30],'target_count':25,'selected_count':len(rows),'shortfall_to_target':25-len(rows),'selection_rule':'All eligible existing canonical train click candidates in sorted group_id order; no model predictions or target annotations used. Original candidate pool capped at three observations per episode.','pilot_exclusion':'Conservative exclusion of all 20 original pilot groups (includes rejected group), entire episodes and exact-image clusters across all observations in those episodes; no sealed target labels loaded.','excluded_pilot_episode_ids':sorted(pe),'excluded_previous_dev_episode_ids':sorted(oe),'excluded_duplicate_cluster_ids':sorted(excluded_clusters),'duplicate_policy':'Canonical SHA256 exact-image clusters only; near-duplicate families unavailable, screen for near duplicates during review before inference.','pool_count':len(cs),'selection_decisions':decisions,'examples':rows})
save('source_hashes.json',sources)
tasks=[{'data':{'example_id':r['example_id'],'image':r['served_image'],'instruction':r['instruction'],'image_sha256':r['image_sha256'],'instruction_sha256':r['instruction_sha256']}} for r in rows]
save('human_review/label_studio_tasks.json',tasks)
episodes=Counter(r['episode_id'] for r in rows);apps=Counter(r['application_package'] for r in rows)
text='# Prospective candidate coverage\n\n20 candidates from 9 fresh episodes and 9 source-tree application packages; 20 distinct canonical exact-image duplicate clusters. This reaches the requested lower bound of 20, but is 5 short of the planning target of 25. No extra data were downloaded or examples fabricated.\n\nAll 20 eligible entries in the existing 88-candidate pool are included, so no prediction-based or target-based subset selection occurred. Selection is source-only and inherits the original pool selection bias (train click actions, at most three observations per episode). Exclusion uses all 20 original pilot groups, a conservative superset of the sealed 19. All observations in excluded episodes supply excluded duplicate clusters.\n\n## Actual episode coverage\n\n| Episode | Candidates |\n|---|---:|\n'+''.join(f'| {k} | {v} |\n' for k,v in sorted(episodes.items()))+'\n## Source-tree application packages\n\n| Package | Candidates |\n|---|---:|\n'+''.join(f'| {k} | {v} |\n' for k,v in sorted(apps.items()))+'\n## Limits and contrasts\n\nNo human contrast categories are approved yet. Instructions include named products/plants, recording menus, delete confirmations, search fields/icons, calendar settings, navigation modes, and spatially qualified controls. This is descriptive instruction coverage, not a verified contrast distribution. The UI requires human contrast coding including other/not_applicable. Actual approved coverage will be reported after review; do not assume attribute/condition diversity.\n\nRepeated observations in an episode are dependent. Statistical reporting must group by episode; only 9 independent episode clusters are available, with 1–3 examples each. All examples are from the retained source shard prefix and are not representative of the complete AndroidControl dataset. Canonical duplicate clusters detect exact image bytes only; near duplicates and unavailable source families are not independently resolved. Human-discovered near-duplicate overlap causes exclusion before predictions. All source instructions preserve whitespace/case, and image bytes match the original canonical image; decoded RGB pixels match source records. The full upstream shard checksum is not attested; retained raw-record hashes are verified.\n\nThe predeclared gate needs at least 18 approved examples, 8 episodes and 7 packages. If review exclusions drop below it, hold the pilot and report a shortfall; no post-prediction replacement. Functional coverage starts at zero verified regions.\n'
(OUT/'coverage_report.md').write_text(text)
log('Stage 3: create old-miss source-only evidence package; no predictions included')
allold=json.loads((J/'all_examples.json').read_text());oldreview=[]
for tid in [58,61,62]:
 rec=next(x for x in allold if x['task_id']==tid)
 shutil.copyfile(J/'screenshots'/f'task-{tid}.png',OUT/'previous_misses'/f'task-{tid}.png')
 for suffix in ['tree.json','tree.pb','observation.json']:
  src=J/'source_evidence'/f'task-{tid}-{suffix}';shutil.copyfile(src,OUT/'previous_misses'/src.name)
 if tid in [58,62]:
  for src in [J/f'task{tid}_source_sequence.json',J/'source_evidence'/f'task-{tid}-next-screenshot.png']:
   shutil.copyfile(src,OUT/'previous_misses'/src.name)
 oldreview.append({'task_id':tid,'instruction':rec['instruction'],'original_approved_visual_rectangle':rec['box'],'original_image_sha256':rec['image_sha256'],'original_annotation_id':rec['annotation_id'],'source_action':rec['source_action'],'verified_action_region':[],'model_outputs_included':False})
save('previous_misses/source_only_cases.json',oldreview)
log('Stage 4: verify unchanged evidence after preparation')
assert all(sha(ROOT/p)==h for p,h in {**baseline,**sources}.items())
save('preservation_verification.json',{'unchanged':True,'historical_files':len(baseline),'source_files':len(sources),'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'inference':False,'cuda':False,'annotations_modified':False})
log('Complete: 20 pending candidates; no predictions, no labels prefilled, no inference')
