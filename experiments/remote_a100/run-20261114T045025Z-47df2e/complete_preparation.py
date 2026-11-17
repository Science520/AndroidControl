from pathlib import Path
from datetime import datetime,timezone
import os,json,subprocess,shutil,importlib.metadata
from collections import Counter
out=Path(__file__).resolve().parent; root=Path.cwd(); dest=root/'experiments/remote_a100/runtime/models'
def now(): return datetime.now(timezone.utc).isoformat()
def save(name,obj):
    with (out/name).open('x') as f: json.dump(obj,f,indent=2); f.write('\n')
def report(name,text):
    with (out/name).open('x') as f: f.write(text)
def cmd(args):
    try:
        r=subprocess.run(args,capture_output=True,text=True,timeout=30); return {'command':args,'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
    except (OSError,subprocess.TimeoutExpired) as e: return {'command':args,'unavailable':type(e).__name__}
print(now(),'Stage 1: verify exact destination mount and unavailable quota tooling',flush=True)
checks=[cmd(['df','-h',str(dest)]),cmd(['df','-i',str(dest)]),cmd(['df','-B1',str(dest)]),cmd(['df','-T',str(dest)]),cmd(['findmnt','-T',str(dest),'-o','TARGET,SOURCE,FSTYPE,OPTIONS'])]
paths=['/usr/lpp/mmfs/bin/mmlsquota','/usr/sbin/quota','/usr/bin/quota','/sbin/quota','/usr/bin/lfs','/usr/sbin/xfs_quota']
quota_paths={p:Path(p).exists() for p in paths}; v=os.statvfs(dest)
quota={'observed_at':now(),'destination':str(dest),'commands':checks,'quota_client_absolute_paths':quota_paths,'filesystem_available_bytes':v.f_bavail*v.f_frsize,'filesystem_available_inodes':v.f_favail,'personal_quota_verified':False,'group_quota_verified':False,'fileset_quota_verified':False,'gate':'blocked_pending_administrator_quota_evidence'}
save('storage_destination_evidence.json',quota)
assert (out/'model_metadata.exit').read_text().strip()=='0'
meta_path=next((out/'model_metadata').glob('download-*.json')); meta=json.loads(meta_path.read_text()); assert meta['status']=='metadata_only_no_weights_downloaded'
save('model_download_manifest.json',meta)
total=sum(m['total_bytes'] for m in meta['models']); reserve=10*1024**3; qwen=next(m for m in meta['models'] if m['id']=='qwen25_vl_3b')['total_bytes']
modelrows='\n'.join(f"| {m['id']} | `{m['revision']}` | {m['total_bytes']:,} | metadata verified; weights absent |" for m in meta['models'])
report('storage_report.md',f'''# Storage quota gate: blocked

Actual destination: `{dest}`.

The requested `df /cpfs01/projects-HDD` examines the container overlay (about 3.1 TiB free), not the intended model filesystem. `findmnt -T` at the exact destination identifies GPFS `cpfs01[/projects-HDD/cfff-a2c078b2901c_HDD/shuhan]`, mounted at the user subtree. Exact-destination df reports about 84 TiB free. Latest statvfs: {quota['filesystem_available_bytes']:,} available bytes and {quota['filesystem_available_inodes']:,} available inodes. These are shared filesystem values, **not remaining personal quota**.

UID/GID 19128 (shuhan); no additional groups. A unique small probe was created, fsynced, read and removed at the exact model destination successfully. Only the pre-existing empty `.download.lock` exists there; no weight files, verified snapshots or partial weight downloads were found.

`quota`, `lfs`, `mmlsquota`, `beegfs-ctl` and `xfs_quota` are absent from PATH. Standard quota client paths, including `/usr/lpp/mmfs/bin/mmlsquota`, are absent. Thus user, group and GPFS fileset limits and remaining allowance cannot be verified here. No quota attestation was fabricated. Public model metadata was fetched without transferring weights.

## Required available quota

| Selected models | Repository bytes | Reserve | Required remaining bytes | Required GiB |
|---|---:|---:|---:|---:|
| Qwen 3B first | {qwen:,} | {reserve:,} | {qwen+reserve:,} | {(qwen+reserve)/1024**3:.2f} |
| All four | {total:,} | {reserve:,} | {total+reserve:,} | {(total+reserve)/1024**3:.2f} |

An administrator must confirm current remaining writable quota for this exact destination, including applicable user/group/fileset limits (or explicitly confirm which limits do not apply), with observation timestamp and evidence. The existing downloader requires a statement no older than 24 hours: confirmed_by, evidence, observed_at, destination, available_bytes. No template has been represented as a valid statement. If only Qwen 3B fits, prioritize it and retain the 10 GiB reserve. No weight download is authorized to pass this failed gate.

Evidence: `storage_evidence.json` and `storage_destination_evidence.json`. The first contains the user's exact parent-path probes; the second resolves the actual mounted destination.
''')
report('model_verification_report.md',f'''# Pinned metadata verified; weights not downloaded

The existing downloader ran with `--metadata-only` in ac_download. It verified each exact upstream commit and obtained file sizes plus upstream LFS SHA256 / Git blob IDs. No safetensors, processor assets or tokenizer files were downloaded. Upstream expected hashes are in model_download_manifest.json; they are not local weight-verification results.

| Model | Pinned revision | Selected bytes | Status |
|---|---|---:|---|
{modelrows}

Selected total {total:,} bytes; all four require {total+reserve:,} remaining bytes including 10 GiB reserve. Local per-file SHA256 verification, native model-loading smoke tests and inference are pending the storage gate. No verified snapshot was overwritten. The exact metadata attempt and log remain under model_metadata/ and logs/model_metadata.log.

After verified quota evidence, use a new timestamped download attempt with the existing downloader and a one-model YAML retaining the exact pinned revision. Download Qwen 3B first; verify every file, then pass its native model-loading smoke test before starting the next model. Do not launch the all-model transfer before this sequential smoke-test gate.
''')
print(now(),'Stage 2: classify visible GPU services and preserve current process states',flush=True)
previous=json.loads((out/'gpu_process_inventory.json').read_text()); procrows=[]; accessible=0; inaccessible=0
for p in Path('/proc').iterdir():
    if not p.name.isdigit(): continue
    try:
        targets=[]
        for fd in (p/'fd').iterdir():
            try:
                t=os.readlink(fd)
                if '/dev/nvidia' in t: targets.append(t)
            except OSError: continue
        accessible+=1
        if not targets: continue
        status=(p/'status').read_text().splitlines(); uid=p.stat().st_uid
        stat=(p/'stat').read_text(); fields=stat[stat.rfind(')')+2:].split()
        procrows.append({'pid':int(p.name),'uid':uid,'state':fields[0],'ppid':int(fields[1]),'start_ticks':int(fields[19]),'namespace_pids':next((s.split(':',1)[1].strip() for s in status if s.startswith('NSpid:')),None),'gpu_device_files':sorted(set(targets)),'classified_in_saved_inventory':any(x['pid']==int(p.name) for x in previous['visible_relevant_processes'])})
    except (OSError,ValueError): inaccessible+=1
holder=Path('/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/ECHO'); train=Path('/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/pancancer_decoder')
static_paths=[holder/'scripts/gpu_utilization_supplement.py',train/'experiments/tea_graph_survival_v1/controller.py',train/'experiments/tea_graph_survival_v1/worker.py',train/'experiments/tea_graph_survival_v1/training.py',train/'experiments/tea_graph_survival_v1/study.py',train/'experiments/hiseqgpt_survival_v1/gpu_holders.py']
(out/'private/source_configs').mkdir()
for i,p in enumerate(static_paths): shutil.copy2(p,out/'private/source_configs'/f'{i}-{p.name}')
statefile=train/'reports/tea_graph_survival_v1/gpu_holder_state.json'
prior_holder_state=json.loads(statefile.read_text()) if statefile.exists() else None
if prior_holder_state is not None: save('private/existing_controller_holder_state.json',prior_holder_state)
gpu_final=[cmd(['nvidia-smi','--query-gpu=index,uuid,name,memory.used,memory.free,utilization.gpu','--format=csv,noheader']),cmd(['nvidia-smi','--query-compute-apps=pid,gpu_uuid,process_name,used_memory','--format=csv,noheader'])]
save('gpu_process_state_verification.json',{'observed_at':now(),'visible_processes_with_gpu_descriptors':procrows,'readable_proc_fd_directories':accessible,'inaccessible_process_directories':inaccessible,'final_gpu_queries':gpu_final,'actions_taken':[],'prior_controller_holder_state_present':prior_holder_state is not None})
rows=[]
for x in previous['visible_relevant_processes']:
    current=next((p for p in procrows if p['pid']==x['pid']),None)
    role='pancancer controller (no CUDA descriptor)' if any(a.endswith('/controller.py') for a in x['argv']) else ('ECHO original artificial-load holder supervisor' if any(a.endswith('gpu_utilization_supplement.py') for a in x['argv']) else ('ECHO holder multiprocessing helper/worker' if '/ECHO' in x['cwd'] else 'genuine pancancer training worker'))
    rows.append(f"| {x['pid']} | {x['uid']} | {x['ppid']} | {x['cuda_visible_devices'] or 'see parent/worker device records'} | {current['state'] if current else 'no current CUDA FD row'} | {role} |")
report('gpu_process_and_restoration_report.md','''# GPU inventory and preservation

No GPU process was stopped, paused, restarted or launched by this run. No existing tmux session was killed. The storage gate blocks model transfer and GPU experiments, so resource interruption is unnecessary. Restoration is not applicable to this run; this is not a claim of a performed restoration.

Four NVIDIA A100-SXM4-80GB devices are visible, driver 550.54.14. GPU inventory, UUIDs, memory/utilization and compute PID queries are in gpu_inventory.json and gpu_process_state_verification.json. nvidia-smi's ordinary process table is empty, while --query-compute-apps exposes eight host PIDs with names [Not Found]. Container /proc PIDs differ; do not send signals using unverified host-to-container mappings.

| Container PID | UID | Parent | CUDA_VISIBLE_DEVICES | Current state | Classification |
|---|---|---|---|---|---|
'''+ '\n'.join(rows)+'''

`gpu_process_inventory.json` contains redacted command lines, cwd, start time, parent, device descriptors and log locations. Full original argv/environment/parent command are in owner-only private/process_restart_snapshots.json; these are captured evidence, not a validated executable restart procedure. The supplemental FD scan records every process whose GPU device descriptors were readable, plus permission/visibility limitations. Ownership cannot be inferred solely from nvidia-smi.

## Inspected mechanisms and future safeguards

- Pancancer uses PyTorch/AdamW. training.fit saves model, optimizer, epoch, history, RNG and signature at configured checkpoint intervals (epoch 1, every 5 epochs and requested milestones), using a temporary file then replacement. Worker training resumes a signature-matching checkpoint and skips verified completed folds. No worker save-on-signal handler was found in the inspected worker/training code; interruption between checkpoints can lose in-progress work. Current checkpoint paths/identity and all preserved outputs must be rechecked before any future stop.
- The controller owns worker scheduling and can replace exited jobs. Its SIGTERM/SIGINT handler enters cleanup; its own stop_children escalates to SIGKILL after 20 seconds. Do not treat that controller implementation as a verified safe checkpoint action. Any authorized future interruption must preserve original configuration, checkpoint state, logs and restart records and account for its supervisor behavior first.
- ECHO scripts/gpu_utilization_supplement.py explicitly implements artificial load, not training. Parent PID 39703 spawns per-GPU workers, has SIGTERM/SIGINT cleanup, and holds an exclusive flock. This identifies the original designated holder implementation; no substitute holder is needed or permitted.
- Pancancer's gpu_holders.suspended_holders uses SIGSTOP/SIGCONT for the original holder. A stopped process can retain CUDA memory. Existing suspension belongs to that controller; this run must not override it or claim those allocations were released. Read recorded states: T means already stopped, R/S means running/sleeping. No signals were sent by AndroidControl.
- Before future GPU work, recheck all process identities and allocation/scheduler requirements. No squeue/sinfo/qstat/bjobs client is available; absence does not prove allocation policy. The user states exclusive allocation, but no GPU workload was launched to exercise it.
- Future restoration must identify the exact original holder process by PID/start time or its recorded launch/configuration, check the lock and process/service state to avoid duplicates, restore original GPU assignments, and verify final CUDA context release and nvidia-smi. If a training session is stopped under authorization, retain its distinct resume procedure; never relabel it as a holder.
''')
print(now(),'Stage 3: record environment readiness without installing or creating CUDA contexts',flush=True)
versions={}
for package in ['torch','torchvision','transformers','accelerate','huggingface_hub','safetensors','Pillow']:
    try: versions[package]=importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError: versions[package]=None
save('environment_inventory.json',{'python':os.sys.version,'executable':os.sys.executable,'packages':versions,'inference_environment_exists':(root/'experiments/remote_a100/runtime/inference-env').exists(),'torch_imported':False,'cuda_context_created':False,'native_processor_smoke_tests':'not_run_weights_absent','review_environment_modified':False})
report('inference_readiness_report.md','''# Inference readiness: not validated

No model weights are present and quota is unverified. No model-loading smoke test or native processor tensor-shape check was run. No CUDA context was created. Package metadata for the current shell Python is in environment_inventory.json; it is not proof of a valid experiment environment. Label Studio's environment was not modified.

Future execution requires a separate experiment environment, verified model files, official Qwen/SmolVLM2 native processors, actual tensor-dimension and GPU memory checks, strict normalized output parsing, and development screenshots before pilot inference. UI-TARS needs a separately validated native prompt/coordinate adapter; the old generic JSON/0–1000 assumptions are not validated for its native resized-pixel outputs. Do not use the existing Mac/MPS model settings for remote A100 inference. Preserve exact prompt/model hashes and a CUDA-specific run configuration only after the corresponding gates pass.
''')
report('model_comparison.md','# Model comparison not available\n\nAll four pinned model repositories have verified public metadata, but no local weights are downloaded or verified. No model loaded or completed inference. Target hit rate, pair joint accuracy, intent switch accuracy, paraphrase consistency, invalid action rate, abstention rate, per-contrast and per-group metrics are **not computed**. No predictions or fabricated zero-valued metrics were created.\n')
print(now(),'Storage and GPU reports completed; quota evidence still required; no weights or CUDA workloads launched',flush=True)
