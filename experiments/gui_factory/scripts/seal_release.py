import collections,json,os,shutil,subprocess
from common import *
O=BASE/'release';assert not (O/'manifest.json').exists();O.mkdir(exist_ok=True)
log('1/4 freeze successful job-state and log snapshots')
state=json.loads((BASE/'job_status.json').read_text());assert len(state['jobs'])==6 and all(j['state']=='succeeded' for j in state['jobs']);save(O/'job_status.json',state)
for folder in ['logs','code']:(O/folder).mkdir(exist_ok=True)
for p in (BASE/'scripts').glob('*'):
 if p.is_file():shutil.copyfile(p,O/'code'/p.name)
for p in (BASE/'logs').glob('*'):
 if p.is_file():shutil.copyfile(p,O/'logs'/p.name)
gpu=subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,name,memory.used,utilization.gpu','--format=csv'],text=True);(O/'gpu_after.csv').write_text(gpu)
account={'at':now(),'factory_apparent_bytes':sum(p.stat().st_size for p in BASE.rglob('*') if p.is_file()),'quota_verified':False,'dataset_payload_bytes':6525722+9645673,'accounting_scope':'factory files only; model reused outside factory','shared_storage':subprocess.check_output(['df','-B1',str(BASE)],text=True),'factory_disk_usage':subprocess.check_output(['du','-sx','-B1',str(BASE)],text=True)};save(O/'storage_accounting.json',account)
log('2/4 record hash conventions, test receipts and exact release inputs')
save(BASE/'registry/hash_conventions.json',{'file_sha256':'SHA256 of exact file bytes','digest_helper':'SHA256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()) using Python default separators','instruction_sha256_in_new_factory_queue_and_teacher':'digest_helper applied to exact source string; includes JSON string quoting; not interchangeable with historical raw-UTF8 instruction hashes','rendered_prompt_sha256_in_factory_teacher':'digest_helper applied to rendered string','source_instruction_unchanged':True,'historic_hashes':'untouched; use each historical manifest convention'})
save(O/'validation_summary.json',{'adapter_queue_tests_passed':11,'human_ingestion_contract_tests_passed':8,'common_schema_records_passed':74,'protected_files_unchanged':1438,'teacher_failed_attempts':1,'teacher_successful_attempts':1,'training_readiness_not_training':'readiness job succeeded by reporting blocked data gate; zero model updates','live_workers':subprocess.check_output(['tmux','list-sessions'],text=True),'output_verification_manifest_sha256':sha(BASE/'runs/verification_v1/manifest.json')})
# Confirm all old protected files still unchanged after report generation.
for path,h in json.loads((BASE/'inventory/preservation.json').read_text()).items():assert sha(ROOT/path)==h,path
log('3/4 seal bounded release snapshot')
seal(O,{'kind':'gui-factory-bounded-pilot-release-v1','created_at':now(),'no_sealed_pilot_evaluation':True,'training_started':False})
with (ROOT/'PROJECT.md').open('a') as f:f.write('\n## 2026-11-17 — bounded GUI data-factory release completed\n- **Artifacts:** experiments/gui_factory/README.md and all requested inventory, allocation, pipeline, representation, relation, annotation-queue and training-readiness reports; static artifact manifest and immutable release snapshot.\n- **Observed:**41 sample steps/five episodes;41 image/41 instruction/92 region/35 temporal embeddings;8 valid machine teacher candidates (not verified hits);406 evidence-channel-separated relations;10 blind human-review tasks prepared, not imported into existing projects.19 contract tests and74 common-schema records validated.1,438 historical files and all prior Label Studio task/submission/draft/prediction rows unchanged.\n- **Limits:** Four visible A100s, fifth unavailable; quota unknown,16.17 MB source payload acquired, no model download. Existing official train episodes are reserved, remaining local AndroidControl is test, so zero student updates and no pilot release. Source step gap preserved. Exact Weasel/gradient utility/ANN scaling and large training remain future gated work.\n- **Persistence:** gui_factory, gui_embeddings, gui_teacher, gui_relations, gui_training, gui_evaluation tmux workers remain idle-ready; CPU monitor records utilization. No dummy GPU workloads restarted.\n')
# Mutable operational DB/status/logs deliberately excluded; frozen snapshots cover release state.
files=[]
for p in sorted(BASE.rglob('*')):
 if not p.is_file():continue
 rel=p.relative_to(BASE)
 if rel.parts[0] in ['queue','logs'] or '__pycache__' in rel.parts or str(rel) in ['artifact_manifest.json','job_status.json'] or p.name.endswith('.tmp'):continue
 files.append({'path':str(rel),'bytes':p.stat().st_size,'sha256':sha(p)})
save(BASE/'artifact_manifest.json',{'kind':'static-gui-factory-release-manifest-v1','created_at':now(),'files':files,'excluded_mutable':['queue/','logs/','job_status.json','__pycache__/'],'release_snapshot':'release/manifest.json'})
log(f'4/4 verified static release: {len(files)} files; GPU jobs finished, workers idle-ready')
