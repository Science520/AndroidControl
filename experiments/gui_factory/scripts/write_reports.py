import collections,json,os,shutil,subprocess,sys
from common import *
def md(name,text):(BASE/name).write_text(text+'\n')
log('1/4 summarize observed inventory and source coverage')
I=json.loads((BASE/'inventory/androidcontrol.json').read_text());S=json.loads((BASE/'datasets/unified_v2/summary.json').read_text());R=json.loads((BASE/'runs/representations_v1/metrics.json').read_text());T=json.loads((BASE/'runs/teacher_v1/metrics.json').read_text());G=json.loads((BASE/'runs/relations_v1/metrics.json').read_text());V=json.loads((BASE/'runs/verification_v1/verification.json').read_text());D=json.loads((BASE/'datasets/discovery/summary.json').read_text())
split=json.loads((ROOT/'data/raw/objects/splits.json').read_text());local={e for es in I['available_shards_episodes'].values() for e in es};missing={k:[e for e in values if str(e) not in local] for k,values in split.items()};save(BASE/'inventory/uncollected_episode_ids.json',missing)
save(BASE/'representation_manifest.json',{'kind':'pointer_to_immutable_representation_manifest','path':'runs/representations_v1/manifest.json','sha256':sha(BASE/'runs/representations_v1/manifest.json'),'encoder_registry_sha256':sha(BASE/'registry/encoders.json'),'input_manifest_sha256':sha(BASE/'datasets/unified_v2/manifest.json')})
md('environment_report.md',f'''# Environment inventory — {now()}

Observed host: dsw-35068-7c896fb5c6-4n5fz. Four NVIDIA A100-SXM4-80GB GPUs are visible, not five. Physical device files are /dev/nvidia3–6; CUDA logical indexes0–3 refer to the four UUIDs in registry/allocation.json. The fifth GPU is unavailable to this namespace and is not claimed as allocated.

Initially all four showed about88% utilization and545 MiB memory. /proc namespace mapping identified workers35864–35867 (NVML IDs3884–3887) belonging to parent35862, ECHO/scripts/gpu_utilization_supplement.py. Its code explicitly declares artificial load and repeatedly multiplies random matrices. Only this verified parent received graceful SIGTERM; all four GPUs became idle. Exact command, process stat and script hash are in inventory/artificial_load_stop.json. This artificial load was not restarted, under the user's no-dummy-workload rule.

No live Pancancer training allocation was identifiable in this process namespace. This is a visibility limit, not a claim that Pancancer is absent everywhere. No genuine research process was stopped, paused, modified or restarted. Existing tmux sessions were preserved; the existing gui_factory session gained separate worker/monitor windows.

Shared CPFS showed approximately79 TiB free of391 TiB. Personal quota remains UNKNOWN: quota/mmlsquota/lfs unavailable. This does not authorize a large download. The bounded source acquisition was16,171,395 bytes (AMEX6,525,722 + Uni-GUI9,645,673), excluding discovery metadata. Derived-artifact budget2 GiB, source-payload cap128 MiB; no model downloaded. Exact current accounting and command outcomes are in inventory/storage_accounting.json and release/storage_accounting.json.

Verified GUI model: Qwen2.5-VL-3B-Instruct revision66285546d2b821cf421d4f5eb2576359d3770cd3; all13 files rehashed against the existing receipt. Full weight hashes are in registry/encoders.json. Other cached biomedical encoders (BioLORD, SapBERT, BioBERT) and pathology weights (DeepSpotM/Virchow) were observed but not used or modified. No suitable independent GUI contrastive encoder was verified locally.

Existing Python environments: isolated Qwen Python3.12 with torch/transformers/numpy; review Python3.12 with Pillow/jsonschema/pyarrow; Anaconda Python3.13 with sklearn/scipy/torch. Existing .venv path is not executable here. No environment was modified or package installed. Registry package-freeze files record exact versions. Environment command details are in inventory/python_environments.json.

Scope: complete repository source inventory and bounded surrounding-workspace directory/model-name discovery. Other projects' multi-terabyte datasets were not recursively scanned or imported. No additional compatible local GUI trajectory dataset was identified in that bounded search; this is not a claim of exhaustive discovery across the entire storage service.
''')
md('resource_allocation.md','''# Resource allocation and budgets

Use only UUIDs in registry/allocation.json. One factory GPU job at a time is enforced by a global advisory lock plus per-UUID lock. Before launch, require <=256 MiB used memory and <=10% GPU utilization. External schedulers do not honor these locks; allocation beyond the visible project devices must be coordinated separately. No existing workload is preempted. CPU workers sleep when no useful job is ready.

| Job | Budget before execution | Observed |
|---|---|---|
| Source acquisition |128 MiB payload; no large downloads without personal quota |16,171,395 bytes + separately accounted metadata |
| Representations |1 A100,16 GiB estimate,10 min estimate,30 min timeout, batch4 |41 screenshots/41 instructions/92 regions/35 transitions; ~7.17 GiB peak allocated, ~7.66 GiB reserved;24.66 s from model construction through features, about92 s worker wall time including imports/hash verification |
| Teacher |1 A100,20 GiB estimate,10 min estimate,30 min timeout, batch2,max128 output tokens |8 retained candidates;13.60 s successful model/decoding stage; attempt1 failed, attempt2 succeeded; see per-batch peaks/logs |
| Relation mining |CPU,10 min timeout,<=128 input examples |41 nodes/406 edges;0.48 s mining stage, excluding interpreter/import startup |
| Training |dataset/split validation first |not launched; no eligible official training/validation pool |

GPU history: logs/gpu_utilization.jsonl (30-second polling, rotated at10 MiB). Brief jobs may fall between samples; per-job torch peak-memory measurements supplement this history. Worker locks are released at job exit. All four visible GPUs were idle again after the pilot. A free GPU need not be filled.

Existing real jobs were left alone. The artificial utilization process was stopped and will not be relaunched. Fifth GPU and personal quota remain unverified.
''')
# Keep per-source summaries concise and distinguish source evidence from recommendations.
remote='\n'.join(f"| {d['repo']} | `{d['revision']}` | {d['total_bytes']:,} | {d.get('license')} |" for d in D if 'repo' in d)
md('dataset_inventory.md',f'''# Dataset inventory and acquisition assessment

[Pre-download ranked plan](datasets/acquisition_plan.md). Official source cards and remote file metadata are preserved under datasets/discovery at pinned commits. Counts below are inventory observations or publisher claims, not measured model results. Remote stored bytes can include duplicate formats/components and differ from expanded disk usage.

| Publisher dataset | Pinned revision | Remote stored bytes | Declared card license |
|---|---|---|---|
{remote}

| Source | Structure, supervision and images | Hierarchy and splits | Evaluation/overlap concerns |
|---|---|---|---|
| [AndroidControl](https://github.com/google-research/google-research/tree/master/android_control) / [paper](https://arxiv.org/abs/2406.03679) |GZIP TFRecord episodes, PNG observations, episode goal and per-action step instructions, raw JSON actions |Serialized accessibility forests; official train/validation/test and test subsplits |Step instructions can repeat across multiple actions; exclude whole existing pilot/dev episodes. README Apache-2.0; paper datasheet also mentions noncommercial use: preserve both and resolve before redistribution. |
| [AITW](https://github.com/google-research/google-research/tree/master/android_in_the_wild) / [paper](https://arxiv.org/abs/2307.10088) |GZIP TFRecord steps, encoded screens of varying resolution; goal, touch/lift gestures, typing/buttons/status |OCR/UI boxes are not accessibility trees; official episode and four OOD splits |Official action-matching metric; Single derives from multistep data, so cross-component leakage risk. Exact downloadable bytes and data-specific license not independently resolved here; not acquired. |
| [AMEX](https://huggingface.co/datasets/Yuxiang007/AMEX) / [paper](https://arxiv.org/abs/2407.17490) |PNG+JSON elements and instruction-action chains; TAP/SWIPE/status preserved, full images in multipart ZIP |Element boxes/descriptions available; no complete raw tree in sample; sample official split unspecified |Publisher reports ScreenSpot/AndroidControl experiments. Shared apps/screens and secondary controls require auditing. Only5-step publisher sample acquired, not94 GB full release. |
| [CMGUI](https://huggingface.co/datasets/alibabagroup/CMGUI) / [paper](https://arxiv.org/abs/2603.08533) |Episode JSONL, variable-resolution PNG, Chinese instructions, pixel touch/lift coordinates and boxes |Explicit train/test files; hierarchy not declared in card |CMGUI-Bench386 episodes/2547 steps; test may allow multiple boxes. Recommended next full source for relational research, but175 GB stored release requires verified quota. |
| [MobileViews](https://huggingface.co/datasets/mllmTeam/MobileViews) / [paper](https://arxiv.org/abs/2409.14337) |Screenshot/view-hierarchy and trace collections; mixed archive components; do not assume every screen has a task instruction/action |View hierarchies; exact per-component split/transition conventions still need archive inspection |Research value for layouts; Android/Rico-like screens and repeated navigation states need duplicate checks. MIT card declaration retained; no acquisition. |
| [Uni-GUI-OpenMobile](https://huggingface.co/datasets/UI-MOPD/Uni-GUI-OpenMobile) / [paper](https://arxiv.org/abs/2607.04425) |Per-episode task.json and PNG; source plan uses0–1000 coordinates; teacher rollout provenance |No raw tree in imported episodes; split1 naming is not treated as train/test declaration |AndroidWorld task overlap; machine rollouts are never human approvals. Four distinct source apps imported,36 supplied steps. One source step-number gap retained. |
| [MemGUI-3K](https://huggingface.co/datasets/lgy0404/MemGUI-3K) / [paper](https://arxiv.org/abs/2606.19926) |Trajectory JSONL plus PNG multipart archives; memory operations and assistant/user records |Explicit train/test trajectories and split index; hierarchy availability unresolved |Long-horizon memory benchmark; source memory/reasonableness labels have their own authority. Audit task/image overlap before mixing; no acquisition. |

## Exact local AndroidControl coverage

Original source object: android_control/android_control-00015-of-00020. Local import is a sequential prefix with40 complete decoded episode records,261 observations; no full shard verified.19 other shards are entirely uncollected, and the remainder of shard15 is uncollected. Full discovered source objects total{sum(x['bytes'] for x in I['remote_objects']):,} bytes (about49.93 GB).

Available episode IDs: {', '.join(sorted(local,key=int))}.

Official local composition:35 train episodes,5 test,0 validation. All35 train episodes belong to prior pilot/development reservations and remain excluded. The5 nonreserved test episodes produce33 observations; these remain test, never pilot extraction/training data. Official split files contain13,603 train,137 validation and1,543 test episodes. Missing episode IDs by split are explicitly recorded in inventory/uncollected_episode_ids.json; available shard/record hashes, partial prefix sizes and upstream object generations are in inventory/androidcontrol.json. Existing TensorFlow Example/protobuf importer is reused through its verified canonical outputs; no TensorFlow reinstall or reinterpretation of action semantics.

## Current imported sample

74 common-schema records:33 untouched official-test AndroidControl references,5 unassigned AMEX steps and36 unassigned Uni-GUI steps. Only the41 unassigned sample steps enter extraction/mining; source splits remain unassigned pending a prospective training/validation design.228 reserved AndroidControl observations are excluded entirely from the new pool. No instruction string is merged based on similarity. No current source sample is called human-approved by this project.
''')
md('data_pipeline_report.md','''# Data pipeline report

Observed: AMEX sample11 files/6,525,722 bytes and four Uni-GUI episode packages9,645,673 bytes were downloaded using exact immutable Hub revisions. Every payload passed expected size plus publisher LFS SHA256 or Git blob SHA1, and a local SHA256 was recorded. Source READMEs, attribution and all original action fields are retained. No archive-wide or full-dataset acquisition is claimed.

Adapters in scripts/adapters.py emit the requested common fields, with unknown hierarchy/app/split/next state as null or unassigned. AndroidControl reuses original canonical TFRecord/protobuf outputs and official split metadata. Source annotations and machine-generated trajectory provenance stay separate. An AMEX TASK_COMPLETE sentinel remains terminal; it is not converted into a click at(0,0). All source instruction spelling and repeated instructions are preserved.

The first unified_v1 checkpoint exposed that all remaining local AndroidControl records were test-only; it remains immutable. unified_v2 adds the bounded Uni-GUI sample. Existing source pixels/records are referenced with hashes; imported new pixels are immutable copies. Nothing is written back to old datasets.

Quality finding: Uni-GUI ExpenseAddMultipleFromGallery contains supplied steps0–12 and14–18. Step13 is missing in the publisher task file. next_screenshot is null at12 rather than manufacturing a12→14 transition. Complete acquisition means all files referenced by the selected source task JSON, not proof of a complete real-world trajectory. Another source episode ID says SystemBrightnessMaxVerify while its query concerns Wi-Fi security; both are preserved, and the mismatch remains a source-quality caveat.

Common split protection excludes prior pilot/dev episodes and their exact image hashes. Cross-split exact duplicates quarantine entire affected episodes. Source test records are excluded before embeddings, teacher prompts and graph construction. Near-duplicate heuristics are candidate discovery only, not a certification of leakage absence.

Manifests: datasets/amex_sample/<revision>/manifest.json, datasets/unigui_sample/<revision>/manifest.json, datasets/unified_v1/manifest.json, datasets/unified_v2/manifest.json. Read-only permissions plus SHA256 detect changes; they are not a WORM storage guarantee. Eleven automated ingestion/queue tests passed; final verification checks1,438 historical files and all existing annotation/task/draft/prediction rows unchanged.
''')
log('2/4 representation, relation and human-review reports')
md('representation_report.md',f'''# Representation extraction report

Observed pilot: {R['unique_images']} unique images, {R['instructions']} exact source instructions, {R['regions']} region vectors and {R['temporal_pairs']} consecutive state-difference vectors across five episodes. All vectors have2048 dimensions. Global/text/region vectors are L2-normalized float32. Five episode means are also saved. No failures or nonfinite vectors in the successful extraction run.

Encoder: verified frozen Qwen2.5-VL-3B-Instruct native vision tower/merger and text decoder, revision66285546d2b821cf421d4f5eb2576359d3770cd3. It is a reused feature baseline, not a separately validated contrastive retrieval model. Vision averages merger tokens; text masked-means final decoder states. No teacher action/target/tree/human annotation enters these inputs. Text limit256 tokens and truncation flags are recorded. Semantic distances are uncalibrated.

Processor: batches4, BF16 SDPA, original resolution recorded, global min64*28*28/max256*28*28 pixels, region max128*28*28. Region representations comprise82 fixed top/bottom partitions plus10 valid publisher UI-element crops. Fixed partitions are not detected UI elements; source boxes do not verify functional clickability. Invalid source geometry is skipped and counted, never clamped. Source layout bounds/counts are retained separately. No dedicated entity/attribute extractor or learned action-conditioned temporal encoder was implemented; raw action metadata accompanies visual deltas.

Model/feature stage: {R['seconds']:.2f} s; {R['images_per_second_end_to_end']:.2f} unique screenshots/s including model construction and all feature types, excluding Python startup and weight-hash I/O. Peak allocated{R['peak_gpu_allocated_bytes']/1024**3:.2f} GiB; reserved{R['peak_gpu_reserved_bytes']/1024**3:.2f} GiB. Worker wall time was approximately92 s including verification/imports. This41-example workload cannot establish large-scale throughput.

Outputs are sharded NPZ with hash-checked image-batch resume and final memory-mappable NPY arrays in runs/representations_v1. Text/region stages restart from frozen inputs after a failure; they do not yet have per-batch resume checkpoints. representation_manifest.json points to the immutable output manifest. Search uses a stored NPY matrix plus sklearn exact cosine neighbors, bounded to top5 links per node. It is not a million-example ANN index; add a pinned FAISS/HNSW backend and shard-level load tests before claiming that scale.
''')
md('relational_mining_report.md',f'''# Relational mining report

Observed: {G['nodes']} source nodes, {G['edges']} stored edges:35 observed source temporal dependencies,103 literal within-dataset action-type similarities,268 uncertain feature/source hypotheses. No confirmed intent complementarity, paraphrase equivalence, target similarity, hard negatives or human-approved relations were established. The supported taxonomy is intent_complementarity, paraphrase_equivalence, target_similarity, action_similarity, temporal_dependency, hard_negative, potential_conflict and uncertain_relation; absence of evidence is represented by zero edges, not fabricated positives.

SQLite nodes are indexed by image hash and episode; edges store relation IDs, evidence channel, evidence payload and status. Immutable snapshot: runs/relations_v1/relations.sqlite3 and relations.jsonl. Incremental store: queue/relations.sqlite3. Human reviews append a separate table/channel; they never overwrite publisher or model evidence. Current incremental relation updates are checkpoint/affected-source plans, not an unattended full recomputation service.

No exact duplicates among the41 pilot images. The cosine neighbor index supplies visual similarity hypotheses and uncalibrated text similarity supplies potential paraphrases. Coordinate differences are not used as complementarity labels. One source step gap prevents a fabricated temporal relation. Query/runtime{G['seconds']:.3f} s excludes interpreter/import startup.

Teacher result:8 retained machine point candidates,8 format/coordinate-valid,0 invalid. No semantic target or functional accuracy measured; no human approvals. First attempt failed in entropy logging after generating an unpersisted batch. Failure code/log are retained; those missing outputs were not reconstructed. Retry succeeded after the logging fix without prompt/parser tuning. First-token entropy is an uncalibrated ranking signal, not semantic confidence; only one model, so disagreement is unavailable.

See relational_utility_design.md for the falsifiable utility hypothesis, matching constraints, intended Weasel paper/code and evidence gates. Gradient utility, marginal validation benefit, exact Weasel reproduction and comparative training remain unrun.
''')
md('annotation_queue_report.md',f'''# Annotation queue report

Generated{G['queue_size']} blind human-review tasks from41 source steps, at most2 per episode. Ranking uses invalid teacher output, first-token entropy where available, visual novelty, episode-goal ambiguity and relation degree; missing teacher uncertainty is null. Model disagreement and verified contrast coverage are unavailable. Expected annotation value is an unvalidated proxy. Exact-image deduplication and cosine>.995 near-duplicate suppression reduce repetition but do not establish semantic uniqueness.

Import package: runs/relations_v1/human_review/label_studio_tasks.json, label_config.xml and images/. It contains only screenshot, exact instruction, source ID and hashes. No model point, action, source thought, score or prefilled approval is visible. This queue is prepared, NOT imported into Projects1–8. Existing sealed pilot unchanged. For a new project, follow the package README and use a separate/local-files document root; relative image URLs require that serving setup and are not automatically live in the existing service.

After submission, use scripts/review_ingest.py with --export, --queue and a NEW --out checkpoint directory. It requires all queued task decisions, exactly one submitted noncancelled human annotation, identity/timestamps, unchanged source data, valid unrotated in-bounds rectangle for approval and matching image dimensions/hashes. Multiple submissions/drafts fail closed for explicit reconciliation. It preserves native export, adds human evidence separately, and emits affected-source update plans. No predictions or training are automatically approved. No new human submissions were available in this sprint, so the real ingestion integration has not been exercised end-to-end on a newly submitted project.

Visual status and functional evidence remain distinct. This queue asks for visual targets only; functional_coverage is not_assessed, interaction_testability not_testable, verified_action_region and interaction_evidence empty. Functional regions require a separate independently evidenced protocol.
''')
md('training_baseline_report.md','''# Baseline training readiness

Observed:0 eligible official-training records and0 validation records in the nonreserved local pool. The35 local AndroidControl training episodes are already reserved for pilot/development; the33 remaining observations are official test. The41 acquired sample steps have unspecified source splits and remain unassigned. No relabeling or test training occurred.

Completed a bounded baseline configuration/readiness artifact, not a trained model. runs/training_readiness_v1/baseline_config.json records action-type/optional point head objectives, fixed per-seed initialization, seeds13/37/73, AdamW schedule,100-update initial cap, batch8, required checkpoint state and validation/throughput logs. A runnable large trainer, LoRA/QLoRA tuning and trained checkpoints are not part of this release. No gradient/marginal-utility comparison ran.

Next dependency: acquire fresh official AndroidControl or CMGUI training episodes plus a separate validation pool, or prospectively register duplicate-component/episode-safe splits for a sufficiently expanded unassigned corpus. Do not decide split assignments from favorable teacher predictions. First measure a small frozen-feature head baseline; only then budget VLM fine-tuning. The19-group sealed pilot remains untouched and is not a training dataset.
''')
log('3/4 reproducibility and persistent service instructions')
for name,python in [('cpu',ROOT/'experiments/remote_a100/runtime/review-env/bin/python'),('gpu',ROOT/'experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python'),('mining',Path('/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/anaconda3/bin/python'))]:
 p=subprocess.run([str(python),'-m','pip','freeze'],capture_output=True,text=True,timeout=60);(BASE/'registry'/f'{name}_requirements.freeze.txt').write_text(p.stdout);save(BASE/'registry'/f'{name}_environment.json',{'python':str(python),'freeze_exit':p.returncode,'stderr':p.stderr})
md('README.md','''# GUI data factory — bounded pilot release

This is a working research prototype with persistent workers and a completed bounded pilot, not a finished large-scale training platform. Observed:41 steps/five episodes,41 screenshot and instruction embeddings,92 region embeddings,35 temporal differences,8 machine teacher candidates,406 evidence-bearing relations and10 human-review tasks. No semantic grounding accuracy or learning-efficiency improvement is claimed.

Read environment_report.md, dataset_inventory.md, resource_allocation.md, data_pipeline_report.md, representation_report.md, relational_mining_report.md, annotation_queue_report.md and training_baseline_report.md. Per-stage immutable manifests are inside datasets/ and runs/; artifact_manifest.json covers this release's static files. job_status.json and queue/jobs.sqlite3 are live mutable operational state and are excluded from that static manifest. release/ contains a frozen status/log snapshot.

## Attach to persistent workers

```bash
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
tmux attach -t gui_factory
tmux attach -t gui_embeddings
tmux attach -t gui_teacher
tmux attach -t gui_relations
tmux attach -t gui_training
tmux attach -t gui_evaluation
```

Each session has a queue window. gui_factory also has a monitor window; its pre-existing user window is preserved. Jobs survive SSH/laptop disconnection while the server/tmux process stays alive. Server reboot requires restarting workers; no service-manager boot integration is claimed. Idle workers wait and do not consume GPU compute.

## Status, logs and restart

```bash
cat experiments/gui_factory/job_status.json
tail -f experiments/gui_factory/logs/gpu_utilization.jsonl
tail -f experiments/gui_factory/logs/worker_embeddings.log
ls experiments/gui_factory/logs/*.attempt*.log
# Restart missing worker sessions/windows after reconnect/reboot:
experiments/remote_a100/runtime/review-env/bin/python experiments/gui_factory/scripts/start_workers.py
# Mark orphaned running jobs failed only if neither recorded process is alive:
experiments/remote_a100/runtime/review-env/bin/python experiments/gui_factory/scripts/jobs.py recover
# Retry a FAILED job only (example; already-successful jobs are rejected):
experiments/remote_a100/runtime/review-env/bin/python experiments/gui_factory/scripts/jobs.py retry 02_teacher_v1
# Submit a new versioned job spec:
experiments/remote_a100/runtime/review-env/bin/python experiments/gui_factory/scripts/jobs.py submit experiments/gui_factory/queue/NEW_JOB.json
```

Queue specs require id,class,argv,gpu,artifact,dependencies,timeout_seconds. Allowed classes:factory,embeddings,teacher,relations,training,evaluation. Use new IDs/output directories for changed datasets, code or protocols. Completion requires exit0 plus output-manifest checksum validation. Failed jobs retain logs and wait for an explicit retry; automatic unlimited retries are intentionally absent. Own job timeout can terminate only its child, never other research workloads. Source acquisition scripts resume verified files; image extraction resumes checksum-verified image shards; teacher resumes completed batches. Text/region stage retry recomputes its outputs from fixed inputs.

## Reproduce / extend

Pinned model revision and hashes: registry/encoders.json. Package versions: registry/*_requirements.freeze.txt. Acquisition plans and upstream Git/LFS checksums: datasets/*_sample/<revision>/{download_plan.json,plan.json,downloads.json,manifest.json}. Unified inputs and exclusions: datasets/unified_v2/. Frozen output configs: runs/representations_v1/config.json and runs/teacher_v1/config.json. Original source artifacts and old reports must not be edited.

Use scripts/embeddings.py --data <relative manifest JSONL> --run runs/NEW_VERSION for a new, validated train/unassigned pool. The current scripts are bounded-pilot implementations; acquisition adapters are only implemented for AndroidControl, AMEX and Uni-GUI-OpenMobile. AITW/CMGUI/MobileViews/MemGUI are researched, not claimed as imported. Exact cosine search and in-memory pilot assembly need sharded/ANN scaling work before million-example use. Additional-model disagreement, entity extraction, learned temporal encoders, unattended annotation-triggered scheduling, trained baseline and relational-utility experiments remain explicit future work.

No training job launched: insufficient valid training/validation data. No sealed pilot evaluation. No human annotation auto-approval. All87 existing tasks,77 submissions,1 draft and25 predictions match the prior backup. Four GPUs visible; personal quota and fifth-device access remain unresolved. The only stopped workload was verified artificial GPU load; it is not restarted.
''')
log('4/4 write reproducibility configuration')
save(BASE/'reproducibility.json',{'created_at':now(),'pilot_selection':'round-robin source episodes max128; actual41','source_download_budget_bytes':128*1024**2,'derived_budget_bytes':2*1024**3,'max_concurrent_gpu_jobs':1,'run_manifests':[str(p.relative_to(BASE)) for p in (BASE/'runs').glob('*/manifest.json')],'model_revision':'66285546d2b821cf421d4f5eb2576359d3770cd3','old_evidence_preserved':True,'split_validation_required_before_training':True,'training_started':False,'sealed_pilot_released':False,'known_failure':'teacher attempt1 entropy logging bug; raw generated batch unavailable; corrected retry separately recorded'})
log('Reports complete')
