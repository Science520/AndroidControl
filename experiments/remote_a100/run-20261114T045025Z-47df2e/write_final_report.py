from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,subprocess,os
out=Path(__file__).resolve().parent; root=Path.cwd()
def read(name): return json.loads((out/name).read_text())
def write(name,obj):
    with (out/name).open('x') as f: json.dump(obj,f,indent=2); f.write('\n')
def report(name,text):
    with (out/name).open('x') as f: f.write(text)
now=datetime.now(timezone.utc).isoformat(); dataset=read('dataset_verification.json'); meta=read('model_download_manifest.json'); storage=read('storage_destination_evidence.json'); backup=read('database_backup.json')
for stage in ['finalization','resources','dataset','model_metadata','preparation_reports']: assert (out/(stage+'.exit')).read_text().strip()=='0',stage
print(now,'All completed preparation stages exit 0; recording blocked-quota handoff',flush=True)
state={'run_id':out.name,'reported_at':now,'status':'blocked_storage_quota_unverified','canonical_checkpoint_id':dataset['checkpoint_id'],'canonical_checkpoint_path':dataset['checkpoint'],'approved_groups':19,'rejected_groups':1,'needs_review':0,'needs_context':0,'instructions':76,'episodes':15,'models_downloaded':[],'models_loaded':[],'models_evaluated':[],'metrics':None,'training_executed':False,'gpu_process_actions':[],'holder_restoration':'not_applicable_no_holder_stopped_by_this_run','required_input':'Administrator evidence of current remaining user/group/fileset quota for exact model destination, with timestamp.'}
write('run_status.json',state)
models='\n'.join(f"| {m['id']} | `{m['revision']}` | {m['total_bytes']:,} |" for m in meta['models'])
required=sum(m['total_bytes'] for m in meta['models'])+10*1024**3; first=meta['models'][0]['total_bytes']+10*1024**3
tmux='/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux'
panes=subprocess.run([tmux,'list-panes','-a','-F','#S:#W #{pane_id} #{pane_pid}'],capture_output=True,text=True,check=True).stdout
write('tmux_final_state.json',{'observed_at':now,'panes':panes,'existing_sessions_stopped':[]})
original=read('private/process_restart_snapshots.json'); identities=[]
for r in original:
    p=Path('/proc')/str(r['pid']); same=False; process_state=None
    try:
        stat=(p/'stat').read_text(); fields=stat[stat.rfind(')')+2:].split(); same=int(fields[19])==r['start_ticks']; process_state=fields[0]
    except OSError: pass
    identities.append({'pid':r['pid'],'same_start_time_still_present':same,'current_state':process_state,'action_by_this_run':'none'})
write('process_identity_final_check.json',{'observed_at':now,'processes':identities,'notes':'Existing controllers can naturally advance workers. No signal/restart was sent by this run. Existing holder suspension belongs to pancancer controller.'})
report('REPORT.md',f'''# AndroidControl ACL 2027: canonical dataset finalized; quota evidence required

Run `{out.name}`. Official finalization and all completed CPU preparation checks exited 0 in persistent remote tmux. **19 approved groups / 76 instructions from 15 episodes** are ready as a sealed evaluation dataset. Original Task 2 remains rejected. Downloads and model experiments are blocked by the required storage quota gate.

## Canonical annotation and dataset

- Checkpoint ID: `{dataset['checkpoint_id']}`.
- Checkpoint: `{dataset['checkpoint']}`.
- Decisions: 20 reviewed; **19 approved, 1 rejected, 0 needs_review, 0 needs_context**. Rejected Task 2 is excluded; synthetic projects are excluded.
- All reviews are submitted self_review by the original annotator. Source-version choices and source/review/proof hashes verify. All 20 review screenshots and all 19 exported screenshot hashes verify. Text/provenance/semantic/geometry checks pass for all 19 core groups.
- Dataset ID: `{dataset['dataset_id']}`. Dataset artifact ID: `{dataset['dataset_artifact_id']}`.
- The existing approved-only collector used the **new** checkpoint. `dataset/` contains model_inputs.jsonl, groups.evaluator_only.jsonl, ground_truth.evaluator_only.jsonl, dataset_manifest.json, image files and a verified artifact seal.
- Only screenshot plus one current instruction reaches the inference backend. Bookkeeping IDs are not included in the model prompt; target information and all other variants remain evaluator-only.
- No annotations changed during finalization; stable fingerprints of Projects 1/5/6 are identical before/after. Existing checkpoint and backup artifacts were preserved; the official latest-checkpoint pointer and session receipt advanced normally.

Details: [annotation finalization](annotation_finalization_report.md), [dataset eligibility](dataset_eligibility_report.md), `dataset_verification.json`, `review_preflight.json`, and the official output `{dataset['official_output']}`.

## Storage and models

The exact destination is GPFS, with {storage['filesystem_available_bytes']:,} shared available bytes and {storage['filesystem_available_inodes']:,} available inodes at the recorded check. The parent /cpfs01/projects-HDD path reports container overlay storage and is not appropriate evidence for this destination. The actual write probe passes. **No user/group/fileset quota is verified**: quota utilities are unavailable, including standard GPFS client locations. No quota statement was invented from df.

Required remaining quota including 10 GiB reserve: **{first:,} bytes ({first/1024**3:.2f} GiB) for Qwen 3B first**, or **{required:,} bytes ({required/1024**3:.2f} GiB) for all four**. Administrator evidence with an observation timestamp and applicable quota limits/remaining bytes is needed before downloading.

Pinned public metadata and upstream expected per-file LFS SHA256/Git blob hashes were refreshed with the existing downloader's metadata-only mode in ac_download:

| Model | Revision | Selected repository bytes |
|---|---|---:|
{models}

No weights, processor assets or tokenizer files were downloaded. No local weight hash manifest or loading success is claimed. `model_download_manifest.json` records upstream expected hashes, not verified local files. Models downloaded: **none**. Models loaded: **none**. Models completing inference: **none**. All requested metrics: **not computed**. No prediction files or fabricated metrics were created.

Details: [storage report](storage_report.md), [model verification](model_verification_report.md), [inference readiness](inference_readiness_report.md), [model comparison status](model_comparison.md).

## GPU allocation and restoration

Four A100 80GB devices are visible. Genuine pancancer workers and their controller, plus the original ECHO artificial-load holder, were identified read-only. Private launch/environment evidence and redacted process inventories were preserved. Existing holder parent/worker states are T (already suspended by the pancancer controller); this run did not cause or change that suspension.

**No GPU process, training job, holder, or existing tmux session was stopped, paused, restarted or killed. No AndroidControl CUDA workload was launched.** Restoration is therefore not applicable to this run; no restoration success is claimed. Host nvidia-smi PID and container namespace differences remain a reason to recheck exact identity before any future stop. Current process states and GPU memory/utilization are recorded. Scheduler clients are absent; no GPU allocation gate was bypassed or exercised.

Details: [GPU process and restoration report](gpu_process_and_restoration_report.md), `gpu_inventory.json`, `gpu_process_state_verification.json`, `process_identity_final_check.json`.

## Training decision

No training launched. Three seeds (13, 37, 71) yield small episode-isolated splits: train/validation/test group counts 12/3/4, 12/3/4 and 13/3/3. These are exploratory feasibility partitions, not evidence of statistical power. Four sampling strategies have equal example counts but do not yet meet matched image exposure and token/optimizer budgets. With quartet preservation and only four unique variants per image, exact per-image exposure can collapse the arms into identical samples. Do not run the unmatched comparison; a defensible design and user confirmation are still required after zero-shot evaluation.

Details: [training status](training_status.md), `training_feasibility.json`.

## Preservation, operations and remaining work

Consistent SQLite backup: `{backup['backup']}`. SHA256: `{backup['backup_sha256']}`. SQLite integrity is ok; backup owner/group/mode are preserved inside an owner-only directory. No passwords, tokens or complete environments were printed.

All long operations ran in remote tmux and have timestamped logs, runner PIDs and exit statuses. Existing ac_prepare/review_service and clinical panes remain; ac_download contains its persistent shell. No evaluation/training/restore sessions were needed because those workloads did not launch. [OPERATIONS.md](OPERATIONS.md) contains exact attach/log commands.

Immediate required input: current administrator quota evidence for the exact model destination. After it passes, use a new append-only download attempt: Qwen 3B first, upstream/local file verification, separate inference environment and native loading/adapter smoke tests, then sequential next models. Revalidate GPU allocation and current process/checkpoint identities before any interruption, preserve exact restoration procedures, run real zero-shot evaluation, and verify restoration of anything actually stopped. Never bypass these pending gates.
''')
report('OPERATIONS.md',f'''# Persistent operations and gated continuation

```bash
cd {root}
{tmux} attach -t ac_prepare
# Or inspect metadata/download shell:
{tmux} attach -t ac_download
# Detach with Ctrl-b then d.
{tmux} list-panes -a -F '#S:#W pid=#{{pane_pid}} command=#{{pane_current_command}}'
tail -n 80 {out}/logs/finalization.log
tail -n 80 {out}/logs/dataset.log
tail -n 80 {out}/logs/model_metadata.log
cat {out}/run_status.json
```

All completed jobs have .exit files; their job windows have exited. The sessions survive SSH/VS Code disconnection and Mac shutdown, but not remote reboot/eviction. No active model transfer, inference or training is running.

Canonical finalization is complete. Do not rerun it merely to download models; use checkpoint `{dataset['checkpoint_id']}` and reverify its seal and the sealed dataset. Preserve prior runs and this directory.

Quota statement must come from real current user/administrator evidence and include confirmed_by (user or cluster_administrator), evidence, observed_at (timezone-aware, within 24 hours), destination (exact models path), available_bytes. Include all applicable user/group/fileset restrictions; shared df values are not quota. Never fill an attestation from the free filesystem value.

The existing downloader interface is:

```text
python experiments/remote_a100/scripts/download_models.py --models <one-model YAML with existing pinned revision> --destination <absolute runtime/models path> --run <new timestamped attempt directory> --quota-attestation <real quota statement JSON>
```

Run only after quota passes, in ac_download using set -Eeuo pipefail, timestamped log, PID and EXIT status trap. Start Qwen 3B alone; do not download the next model before its verified native model-loading smoke test. Do not use GPU for the transfer. The current metadata-only invocation is preserved in run_metadata.sh and transfers no weights.

Subsequent GPU work must first recheck the current controller/worker/holder identities, checkpoint and supervisor behavior, allocation, and exact restore procedures. Do not use stale historical PIDs or start a substitute holder. Training remains unapproved and scientifically gated; do not launch it from these operations notes.
''')
with (root/'PROJECT.md').open('a') as f:
    f.write(f"\n## {now} — canonical human review completed; model transfer quota-gated\n- **Run:** {out.relative_to(root)}. Official finalization exits 0; checkpoint {dataset['checkpoint_id']} at {dataset['checkpoint']}. 20 self_reviews: 19 approved, Task 2 rejected. All binding/content/screenshot checks passed for eligible groups; original Project 1/5/6 fingerprints unchanged.\n- **Dataset:** sealed 19 groups / 76 instructions / 15 episodes; evaluator labels isolated, no episode/image split leakage. Source and dataset hashes independently verified; consistent SQLite backup retained.\n- **Storage/models:** actual destination is GPFS, unlike overlay parent. Write permission and shared free space verified, but personal/group/fileset quota unavailable. Pinned public metadata for four models refreshed; no weights downloaded. Need {first:,} bytes remaining including reserve for Qwen 3B, {required:,} bytes for all four. Administrator quota evidence requested.\n- **GPU/training:** no CUDA work or process/session stop; pre-existing ECHO holder suspension belongs to pancancer controller and remains unchanged. Small split diagnostics prepared for 3 seeds; unmatched image exposure blocks valid four-arm comparison. No training or metrics.\n- **Reports:** REPORT.md, annotation_finalization_report.md, storage_report.md, model_download_manifest.json, model_verification_report.md, dataset_eligibility_report.md, training_status.md, GPU and inference-readiness reports, OPERATIONS.md. All artifacts append-only; no validation gate bypassed.\n")
files={}
for p in sorted(out.rglob('*')):
    if p.is_file() and 'logs' not in p.relative_to(out).parts and p.suffix!='.exit' and p.name!='static_artifact_manifest.json':
        with p.open('rb') as f: files[str(p.relative_to(out))]=hashlib.file_digest(f,'sha256').hexdigest()
write('static_artifact_manifest.json',{'created_at':now,'scope':'Static files; live logs and exit-status receipts are retained but excluded from this manifest','files':files})
print(datetime.now(timezone.utc).isoformat(),'Final report and',len(files),'static file hashes written; awaiting real quota evidence',flush=True)
