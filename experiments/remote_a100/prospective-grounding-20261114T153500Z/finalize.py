import datetime,hashlib,json
from pathlib import Path
O=Path(__file__).resolve().parent;ROOT=O.parents[2]
def log(x):print(datetime.datetime.now(datetime.timezone.utc).isoformat(),x,flush=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
log('Stage 1: verify history, source files and preregistration unchanged')
historical=json.loads((O/'historical_hashes_before.json').read_text());sources=json.loads((O/'source_hashes.json').read_text());prereg=json.loads((O/'preregistration.json').read_text())
for p,h in {**historical,**sources}.items():assert sha(ROOT/p)==h,p
for p,h in prereg['sha256'].items():assert sha(O/p)==h,p
m=json.loads((O/'candidate_manifest.json').read_text());rows=m['examples'];sg=[json.loads(l) for l in (ROOT/'data/canonical/split_grouping_manifest.jsonl').read_text().splitlines()]
for r in rows:
 assert sha(O/r['image'])==r['image_sha256']
 o=json.loads((ROOT/r['source_observation_path']).read_text());assert 'splits.json:train' in o['source']['source_memberships']
 assert r['episode_id'] not in set(m['excluded_pilot_episode_ids']+m['excluded_previous_dev_episode_ids'])
 assert r['duplicate_cluster_id'] not in m['excluded_duplicate_cluster_ids']
 assert r['visual_target_region'] is None and not r['verified_action_region'] and not r['interaction_evidence']
assert len({r['image_sha256'] for r in rows})==len(rows)==20
imported=json.loads((O/'import_validation.json').read_text());assert imported['projects_1_to_7_unchanged'] and imported['annotations']==imported['predictions']==imported['drafts']==0
assert '15 passed' in (O/'contract_tests.log').read_text()
gate=json.loads((O/'review_gate.log').read_text());assert not gate['review_structure_valid'] and not gate['inference_authorized'] and 'submitted annotation required' in gate['error']
log('Stage 2: validate deliverable inventory and record completion')
required=['prospective_grounding_protocol.md','clickable_region_schema.json','previous_miss_review.md','candidate_manifest.json','project.json','coverage_report.md']
assert all((O/n).is_file() for n in required)
save('final_validation.json',{'completed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'awaiting_human_submissions','project_id':8,'task_ids':list(range(68,88)),'candidates':20,'episodes':9,'application_packages':9,'historical_files_unchanged':len(historical),'source_files_unchanged':len(sources),'preregistration_hashes_verified':True,'projects_1_to_7_unchanged':True,'contract_tests_passed':15,'real_unsubmitted_gate_refused':True,'new_predictions':0,'gpu_commands':0,'inference':False,'training':False,'downloads':False})
with (ROOT/'PROJECT.md').open('a') as f:
 f.write('\n## '+datetime.datetime.now(datetime.timezone.utc).isoformat()+' — prospective grounding review prepared\n- **Completed:** Created Project 8 (tasks 68–87) for 20 source-verified candidates from 9 new episodes and 9 application packages, excluding all prior development/pilot episodes and their exact-image clusters. Visual-target and independently verified action regions are distinct; no boxes or predictions prefilled.\n- **Files:** experiments/remote_a100/prospective-grounding-20261114T153500Z/ contains preregistered protocol, region JSON Schema, source-only previous-miss review, candidate/coverage manifests, read-only review validator/tests and Label Studio receipts.\n- **Validation:** 15 contract tests pass; unsubmitted real export fails review gate. All 425 historical files, '+str(len(sources))+' source files and Projects 1–7 contents unchanged. Original 10/10 validity and 7/10 hits preserved.\n- **Status:** Awaiting human submissions at http://127.0.0.1:8081/projects/8/data/. Only 20 candidates available toward target 25; 9 episode clusters, human contrast/functional coverage pending. No inference, downloads, training, GPU/Pancancer/holder changes or service restart.\n')
log('Stage 3: seal all preparation artifacts except self and active finalization log')
files=[{'path':str(p.relative_to(O)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(O.rglob('*')) if p.is_file() and p.name not in ['artifact_manifest.json','finalize.log']]
save('artifact_manifest.json',{'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':files,'excluded':['artifact_manifest.json (self)','finalize.log (active log)'],'private_artifacts':'private/ is owner-only and Git-ignored; hashes preserve local provenance, not authorization to publish private backup contents.'})
log(f'Complete: {len(files)} artifacts sealed; project 8 awaits human review; no inference')
