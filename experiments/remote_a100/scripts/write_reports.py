"""Report observed preparation results; absent experiments remain N/A."""
from pathlib import Path
from datetime import datetime,timezone
import csv,hashlib,importlib.metadata,json,os,platform,shutil,subprocess
ROOT=Path(__file__).resolve().parents[3]
RUN=Path(os.environ.get('AC_RUN_DIR') or Path('/tmp/ac_remote_run_path').read_text().strip())
def log(s):print(datetime.now(timezone.utc).isoformat(),s,flush=True)
def write(name,text):
 with (RUN/name).open('x') as f:f.write(text)
def dump(name,data):write(name,json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def read(name):return json.loads((RUN/name).read_text())
log('verify prerequisite completion markers')
for name in ['bootstrap','migrate','reconciliation_tests','download_tests','create_review','preservation','review_ui_checks']:
 assert (RUN/(name+'.exit')).read_text().strip()=='0',name
summary=read('dataset_eligibility_summary.json');review=read('review_project.json');preserve=read('source_preservation.json')
models=read('evidence/download-20261113T160240Z-3f5a54.json')['models']
processes=read('evidence/gpu_process_observations.json')
log('capture final GPU and process status without changing any process')
final_smi=subprocess.run(['nvidia-smi'],capture_output=True,text=True,check=True).stdout
write('evidence/nvidia-smi.final.txt',final_smi)
query=subprocess.run(['nvidia-smi','--query-gpu=index,uuid,name,memory.used,memory.total,utilization.gpu','--format=csv'],capture_output=True,text=True,check=True).stdout
write('evidence/gpu.final.csv',query)
visible=subprocess.run(['nvidia-smi','--query-compute-apps=pid,process_name,gpu_uuid,used_memory','--format=csv'],capture_output=True,text=True).stdout
write('evidence/gpu.compute_process_query.txt',visible)
for row in processes:
 p=Path('/proc')/str(row['pid'])
 try:
  row['still_same_process']=p.stat().st_uid==row['uid'] and (p/'stat').read_text().split()[21]==row['starttime_ticks']
 except (OSError,KeyError):row['still_same_process']=False
panes=subprocess.run(['/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux','list-panes','-a','-F','#S:#W pid=#{pane_pid} command=#{pane_current_command}'],capture_output=True,text=True,check=True).stdout
write('evidence/tmux.final.txt',panes)
resource={'checked_at':datetime.now(timezone.utc).isoformat(),'designated_holders_verified':False,'holders_paused':[],
 'experiment_gpu_assignments':[],'experiment_gpu_pids':[],'gpu_processes_stopped':[],'holders_restarted':[],
 'restoration_status':'not_required_no_holders_or_GPU_processes_were_changed','candidate_processes':processes,
 'allocation_status':'blocked_pending_explicit_designation_and_allocation','tmux_panes':panes}
dump('gpu_resource_report.json',resource)
log('write unavailable experiment outputs with null metrics')
metrics={}
for m in models:
 metrics[m['id']]={'status':'not_evaluated','evaluated_groups':0,'target_hit_rate':None,'pair_joint_accuracy':None,
 'intent_switch_accuracy':None,'paraphrase_consistency':None,'invalid_action_rate':None,'abstention_rate':None,
 'per_contrast_type':None,'episode_cluster_bootstrap':None,
 'blockers':['no_completed_human_self_review','model_weights_not_downloaded','GPU_allocation_unverified','inference_environment_and_native_adapters_not_smoke_validated']}
dump('metrics.json',metrics);write('predictions.jsonl','')
write('per_group_results.csv','model_id,group_id,episode_id,target_hit_rate,pair_joint_accuracy,intent_switch_accuracy,paraphrase_consistency,invalid_action_rate,abstention_rate\n')
write('error_analysis.csv','model_id,group_id,variant_id,measured_error,causal_hypothesis,manual_review_required\n')
dump('training_feasibility.json',{'status':'blocked_experiment_1_not_completed_and_reviewed','training_executed':False,
 'training_smoke_test_executed':False,'independent_split_validated':False,'training_groups':None,'validation_groups':None,'test_groups':None,
 'planned_model':'qwen25_vl_3b','planned_seeds':[13,37,71],
 'planned_conditions':['random_individual','intent_balanced','paraphrase_preserving','pair_preserving'],
 'required_matching':['initial_weights','total_examples','actual_nonpadding_tokens','image_exposure','optimizer','learning_rate','steps','precision','seeds'],
 'limitations':['20 candidates are not 20 approved groups','No independent split or test set was fabricated','Use group/episode/duplicate-connected partitions','If a valid split is infeasible, only a training-pipeline smoke test is permissible after prerequisites']})
manifest={'status':'blocked_storage_quota_unconfirmed','weights_downloaded':False,'successfully_downloaded_models':[],
 'metadata_verified_at':'2026-11-13T16:02:49Z','destination':str(ROOT/'experiments/remote_a100/runtime/models'),
 'total_selected_file_bytes':sum(m['total_bytes'] for m in models),'storage_quota_confirmed':False,
 'models':[{**m,'status':'metadata_verified_weights_not_downloaded','files_verified_locally':False} for m in models],
 'license_checks':{'qwen25_vl_3b':{'license':'Qwen RESEARCH LICENSE AGREEMENT','scope':'non-commercial research/evaluation','source':'https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct/blob/66285546d2b821cf421d4f5eb2576359d3770cd3/LICENSE'},
 'other_models':'Pinned repository card metadata: apache-2.0; not gated. License files will be retained and hash checked with snapshots.'}}
dump('model_download_manifest.json',manifest)
write('model_comparison.md','# Model comparison — no inference executed\n\n| Model | Pinned revision | Files (GB, metadata) | Download | Inference | Metrics |\n|---|---|---:|---|---|---|\n'+''.join(f"| {m['repo_id']} | `{m['revision']}` | {m['total_bytes']/1e9:.3f} | Not started: quota unconfirmed | Not executed | N/A |\n" for m in models)+'\nAll four public repositories were reachable and ungated at these pinned revisions. Public metadata is not a downloaded-model checksum verification.\n\nNative model interfaces remain unvalidated on this server. The legacy `uitars_1000` parser has synthetic tests, but this does not establish native UI-TARS-1.5 coordinate units. The [official coordinate guide](https://github.com/bytedance/UI-TARS/blob/main/README_coordinates.md) describes resized-image pixel coordinates. A dedicated native prompt/processor/coordinate smoke test is required; the generic JSON condition must not be silently used. No prompt selection or test-set inference occurred.\n\nQwen 3B uses the [pinned research license](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct/blob/66285546d2b821cf421d4f5eb2576359d3770cd3/LICENSE); the other pinned cards identify Apache 2.0.\n')
write('environment_report.md',f'''# Remote environment verification

Observed on Linux host `dsw-35068-7c896fb5c6-4n5fz`, not the Mac. Ubuntu 22.04.4 userspace; kernel 3.10.0-1160.el7.x86_64. UID/GID 19128 (shuhan). See `evidence/environment_initial.txt` for raw checks.

Four NVIDIA A100-SXM4-80GB devices are visible. NVIDIA-SMI reports driver 550.54.14 and CUDA capability 12.6; this is not an installed PyTorch/CUDA runtime validation. Initial memory usage was 51,238 / 24,162 / 35,608 / 39,510 MiB, with 92–98% utilization. No GPU was allocated to this task. NVIDIA-SMI's process table is empty despite active utilization, consistent with limited container process visibility; ownership cannot be inferred from that table.

The filesystem reports about 85 TiB free shared space; RAM reports about 1.8 TiB available. No quota, Slurm, PBS, Lustre-quota, Spectrum-Scale-quota or BeeGFS CLI was found in PATH. User quota and cluster allocation policy remain unconfirmed. Four active pancancer training workers explicitly use GPUs 1,3,2,0. ECHO PID 39703 and children run `gpu_utilization_supplement.py`; this is NOT confirmed as the designated holder service. All were left running. Exact scoped observations: `evidence/gpu_process_observations.json`.

The copied `.venv` targets macOS and remains unchanged. A separate Linux Python 3.12.12 environment at `experiments/remote_a100/runtime/review-env` runs Label Studio 1.23.2 and SDK 2.1.2. Actual dependencies are recorded in `review-environment.freeze.txt`. Baseline: 40 tests passed; reconciliation suite: 43 passed; downloader tests: 4 passed separately. Inference dependencies are NOT installed or smoke validated; proposed pins are marked unvalidated.

Original state was copied with SQLite online backup into an isolated runtime; database integrity passed. Old projects and credentials remain private. The active service uses the copied database and binds only to 127.0.0.1:8080 inside `ac_prepare:review_service`. Service process PID at report time: 118656. No Mac file was accessed or overwritten.

Persistent sessions at report time:
```
{panes}```

No `ac_download`, `ac_eval` or `ac_train` session was created because those phases were not ready. tmux survives SSH disconnect and Mac shutdown, not server reboot/eviction. If the cluster requires scheduler allocation, obtain it before any GPU work.

Final device snapshot:
```
{final_smi}```
''')
write('annotation_reconciliation_report.md',f'''# Annotation reconciliation

20 source groups; four valid Project 5 submissions (annotation IDs 23–26) remain bound to their original frozen sources. They are not approvals. All original records and historical files were preserved; {preserve['files_checked']} original file hashes were rechecked with zero changes.

The copied database is newer than the earlier November 13 audit: source statuses are 19 submitted and one rejected. Drift against the frozen session now affects tasks 4, 5, 6, 9, 13. Task 5 adds notes and its old native draft 24 is absent from current Project 1; it remains preserved in the historical session. Task 4 differs in notes/status/boxes; task 6 in confidence/semantic checks; task 9 in status/boxes; task 13 in confidence/notes/semantic checks. Exact values, timestamps and hashes are in `audit/source_drift.json` and `audit/draft_resolutions.json`.

The original workflow intentionally refuses drift. The new `pilot-source-reconciliation-v2` session embeds the immutable historical session and separately snapshots current originals. Each proof binds the current source fingerprint, historical source, historical resolution, and editable baseline. It does not transfer old approval or silently merge fields. All 20 new tasks require a personal source-version choice, reason, self_review type and review decision. Exact-version choices must match edited content; any change requires manual_reconciliation. Original rejections require explicit new evidence before a different decision can enter the collector.

Project 6: {review['url']}
New session: `{review['session']}`
Pre-review checkpoint: `{review['checkpoint']}`
Checkpoint ID: `{summary['latest_canonical_checkpoint']['checkpoint_id']}`

API verification: 20 tasks, zero human review submissions; all original screenshots served with matching SHA256; original Projects 1 and 5 fingerprints unchanged. Review form choices were parsed and checked. Browser layout/edit/submit interaction was not tested. Source-version choices and semantic resolution remain pending human review. Task 2 source remains rejected (review task 48); no decision was entered on the user's behalf.

A post-review canonical checkpoint must be created using `finish_review.py` only after every task has a human decision. The current pre-review checkpoint is not a completed approval checkpoint.
''')
write('dataset_eligibility_report.md','''# Approved-only dataset eligibility

Human-approved groups: **0**. Groups in the prepared dataset: **0**. Groups actually evaluated: **0**. Twenty original pilot groups are excluded; see `audit/exclusions.jsonl` and `audit/status_by_group.csv` for each reason.

The existing `exporter.collect` and pilot dataset builder were reused. Current source/historical proof hashes, review-data bindings, reviewer identity, explicit source-version decisions, original rejection protection, content validity and screenshot integrity are enforced before eligibility. No automatic approval occurred. Four Project 5 draft resolutions cannot grant eligibility.

Files under `dataset/`: `model_inputs.jsonl`, `groups.evaluator_only.jsonl`, `ground_truth.evaluator_only.jsonl`, `dataset_manifest.json`, and `artifact_manifest.json`. The empty JSONL files represent zero eligible groups, not zero accuracy. Every one of the 20 review screenshots was verified against its original hash, although none entered evaluation.

The model interface remains restricted to original screenshot and one instruction. IDs are external bookkeeping. Boxes, click points, source goal/action, accessibility trees, siblings, notes and review information are evaluator-only. Semantic checks represent human judgments; the software cannot independently prove semantics.

After personal review, create a fresh canonical checkpoint and a new append-only dataset run. Never modify this empty snapshot to make it appear approved.
''')
write('research_memo.md','''# Research interpretation

The relational utility hypothesis remains **untested**. There are no model-generated predictions, measured performance values, learning curves, or training results in this run. Null/N/A is not zero.

This run establishes a remote human-review workflow with explicit source-version lineage, tested approval gates, preserved originals, and a verified empty approved-only dataset. It does not establish that relationship preservation improves GUI grounding, generalization, or data efficiency.

Required sequence: complete human decisions; freeze and validate eligible data; confirm storage quota and GPU allocation/holder identities; download pinned weights with file verification; validate an isolated inference environment and native prompt/coordinate adapters on development-only inputs; then run zero-shot evaluation on four independent instructions per group. Bootstrap episodes rather than treating variants as independent samples. Preserve invalid outputs and abstentions separately and document any legacy metric convention.

Only after successful zero-shot results are personally reviewed may training feasibility proceed. Keep whole group/episode/duplicate components in one partition, exclude final test data from training, and match actual token budgets and image exposure across conditions. If the pilot cannot support independent partitions, report that limitation and perform only an authorized training-pipeline smoke test after prerequisites. No large-scale training is scheduled.
''')
status={'run_id':RUN.name,'state':'awaiting_human_review_and_resource_clarification','human_approved_groups':0,'evaluated_groups':0,
 'models_downloaded':[],'models_completed_inference':[],'training_executed':False,
 'phases':{'0':'environment_verified_GPU_allocation_blocked_no_holders_changed','1':'remote_repository_preserved_Linux_review_runtime_ready_tests_passed',
 '2':'explicit_reconciliation_workflow_ready_20_personal_reviews_pending','3':'empty_approved_only_snapshot_verified',
 '4':'pinned_metadata_verified_downloads_blocked_quota_unconfirmed','5':'not_ready_inference_environment_and_native_adapters_not_validated',
 '6':'blocked_no_approved_data_weights_GPU_allocation_or_smoke_tests','7':'not_applicable_no_predictions','8':'blocked_Experiment_1_not_completed_and_reviewed',
 '9':'preparation_and_blocker_reports_written_no_experimental_claim'},'hypothesis':'untested'}
dump('run_status.json',status)
write('REPORT.md',f'''# Remote A100 experiment — preparation complete, experiments blocked

Run `{RUN.name}`. This is a verified preparation and human-review handoff, not a completed model experiment.

| Outcome | Observed status |
|---|---|
| Human-approved groups | 0 |
| Actual evaluated groups | 0 |
| Review project | [Project 6]({review['url']}) — 20 tasks awaiting individual decisions |
| Source drift | Tasks 4, 5, 6, 9, 13; exact historical/current versions preserved |
| Original files | 7,374 hash-checked, zero changes |
| Existing tests before changes | 40 passed |
| Tests after reconciliation | 43 passed |
| Downloader integrity/quota tests | 4 passed |
| Models downloaded | None; all four pinned public metadata records verified |
| Models completing inference | None |
| Measured metrics | N/A; `metrics.json` contains null values |
| Training | Not run; prerequisite experiment and human review incomplete |
| Hypothesis | Untested |

## Required human actions

1. Open Project 6 on the remote Label Studio service (forward remote port 8080). Personally inspect each screenshot, the frozen/current/working versions and proposals. Choose the matching source version or manual_reconciliation, record the reason, select self_review, choose approved/needs_review/needs_context/rejected, then Submit. Task 2 stays rejected unless you explicitly record new evidence and change your decision. The application credentials are in the private copied `runtime/review/state/credentials.json`; they were not printed or committed.
2. Identify the exact designated GPU holder service/PIDs and allocated GPUs. The four GPUs currently have active pancancer workloads. ECHO PID 39703 is a candidate utilization process, not a confirmed designated holder. No current process was signaled.
3. Confirm remaining quota for the model destination. Selected pinned model files total {manifest['total_selected_file_bytes']/1e9:.2f} GB; the downloader requires an additional 10 GiB reserve. The shared filesystem's free space does not establish user quota.

Then run the guarded completion command in `OPERATIONS.md`. It refuses missing decisions and makes a new checkpoint/export; it never automatically starts evaluation or training.

## Resource accounting

No holders were paused; no GPU was allocated; no inference/training PID was started; no GPU process was stopped; no holders were restarted. Restoration was unnecessary because resource state was never changed. Recorded candidate processes were rechecked by PID/UID/start time; see `gpu_resource_report.json`. Final raw GPU output is `evidence/nvidia-smi.final.txt`.

Persistent service: `ac_prepare:review_service`, PID 118656 at report time. Attach: `tmux attach -t ac_prepare:review_service`. Log: `{RUN}/logs/review_service.log`. Preparation/test processes completed with exit 0; the review service intentionally remains available across SSH disconnection. No download/eval/train sessions are active.

## Artifacts and limits

The required output files are present: environment and reconciliation reports, dataset eligibility report, download manifest, model comparison, empty predictions, null metrics, header-only per-group/error CSVs, training feasibility, research memo, and this report. See `OPERATIONS.md` for exact attach/status/finalization commands. Original snapshots, current/frozen comparisons, pre-review checkpoint, code before/after, pinned model revisions, dependencies and logs are preserved.

The copied Linux review runtime is independent of the Mac source and the transferred original database. The review API/form and all screenshot hashes passed verification; browser interaction remains untested. Inference packages, dedicated UI-TARS native prompt/coordinate handling and live model smoke tests remain unfinished and block evaluation. The 0–1000 parser's synthetic tests do not establish the native coordinate format of UI-TARS-1.5.
''')
log('reports written; measured experiment fields remain null')
