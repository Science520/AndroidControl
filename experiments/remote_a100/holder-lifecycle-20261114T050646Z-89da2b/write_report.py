from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,csv,io,os
out=Path(__file__).resolve().parent; root=Path.cwd()
def read(name): return json.loads((out/name).read_text())
def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def save(name,obj,private=False):
    p=out/name
    with p.open('x') as f: json.dump(obj,f,ensure_ascii=False,indent=2); f.write('\n')
    if private: p.chmod(0o600)
def write(name,txt):
    with (out/name).open('x') as f: f.write(txt)
assert (out/'lifecycle_inspection.exit').read_text().strip()=='0'
now=datetime.now(timezone.utc).isoformat(); classified=read('classified_processes.json'); initial=read('gpu_initial.json'); final=read('gpu_final.json'); actions=read('lifecycle_actions.json'); manifest=read('private/restoration_manifest.json'); status=read('private/configuration/1-gpu_utilization_supplement.json')
assign={g['worker_pid']:g['gpu'] for g in status['gpus']}; gpumap={}
for row in csv.reader(io.StringIO(initial['queries'][1]['stdout'])):
    gpumap[int(row[0])]=row[1].strip()
save('private/holder_gpu_assignment_supplement.json',{'at':now,'restoration_manifest_sha256':sha(out/'private/restoration_manifest.json'),'assignments':[{'pid':pid,'gpu_index':i,'gpu_uuid':gpumap[i],'source':'original holder saved status, verified current PID/start-time suspension identity'} for pid,i in assign.items()],'holder_supervisor_pid':39703,'holder_supervisor_assignment':'all four devices via original nvml device enumeration'},private=True)
rows=[]
for x in classified['processes']:
    gpu=assign.get(x['pid'],x.get('gpu_assignment_environment'))
    if x['pid']==39703: gpu='all four'
    if gpu is None: gpu='none directly'
    role='original holder supervisor' if x['pid']==39703 else ('holder CUDA worker' if x['classification']=='gpu_holder_keepalive' else ('multiprocessing resource tracker' if x['classification']=='resource_monitor' else ('training controller' if x['pid']==26041 else 'TEA-graph scientific training worker')))
    rows.append(f"| {x['pid']} | {x['ppid']} | {x['uid']} | {gpu} | {x['state']} | `{x['classification']}` | {role} |")
def gpu_rows(d):
    return [[v.strip() for v in row] for row in csv.reader(io.StringIO(d['queries'][1]['stdout']))]
a=gpu_rows(initial); b=gpu_rows(final)
gpu_table='\n'.join(f"| {x[0]} | {x[4]} | {x[5]} | {x[6]} | {y[4]} | {y[5]} | {y[6]} |" for x,y in zip(a,b))
hostrows=[]
for row in csv.reader(io.StringIO(initial['queries'][2]['stdout'])):
    hostrows.append(f"| {row[0].strip()} | {row[1].strip()} | {row[3].strip()} | `unknown` (host/container PID mapping unverified) |")
text=f'''# GPU holder lifecycle report

Run `{out.name}`. Read-only inspection completed successfully in persistent `ac_prepare`. **No process was stopped, resumed, terminated or restarted by AndroidControl. No scientific workload was interrupted.**

The original ECHO holder is confirmed, but its supervisor and four GPU workers were already SIGSTOP-suspended by genuine pancancer controller **26041** before this task. Current high GPU utilization belongs to genuine research work, not to those stopped holder workers. The existing controller retains exact holder PID/start-time identities and restores them with SIGCONT in its cleanup path. Killing/restarting the holders would invalidate that original restoration relationship; starting artificial load now would override the genuine controller's suspension. These constraints prevent a safe independent holder shutdown/restart during the current research run. No desired GPU release or completed restoration is claimed.

## Initial and final GPU measurements

Initial query {initial['at']}; final query {final['at']}. Four NVIDIA A100-SXM4-80GB GPUs, 81,920 MiB total each. Measurements can fluctuate with uninterrupted genuine jobs.

| GPU | Initial used | Initial free | Initial utilization | Final used | Final free | Final utilization |
|---|---|---|---|---|---|---|
{gpu_table}

No holder-memory release occurred because no holder was terminated. SIGSTOP suspends computation but retains CUDA allocations. Each GPU has a 536 MiB NVML process entry consistent with the holder workers, but exact host-to-container PID attribution is not proven; do not claim verified per-holder memory accounting. Roughly 40–55 GiB free device memory is not an idle GPU: genuine training remains active. No inference availability or latency benchmark was established.

## Classified visible processes

All listed processes are owned by UID 19128 (shuhan). T means already stopped; R/S mean running/sleeping at the snapshot. Full redacted argv, cwd, start times, CUDA device descriptors and log paths are in `classified_processes.json`.

| Container PID | Parent | UID | GPU assignment | State | Classification | Role |
|---|---|---|---|---|---|---|
'''+ '\n'.join(rows)+f'''

The holder's saved status binds workers 39706/39707/39708/39709 to visible GPUs 0/1/2/3. Exact current start times match the genuine controller's suspension record. No genuine inference job was identified among these processes. Unknown or inaccessible processes remain untouched.

The ordinary nvidia-smi process table is empty inside this namespace, but compute-app queries expose the following host PIDs. This kernel does not expose NSpid mapping for the inspected processes, and names are [Not Found]. Their namespace correspondence is not guessed:

| NVML host PID | GPU UUID | Memory | Classification at host-PID level |
|---|---|---|---|
'''+ '\n'.join(hostrows)+f'''

## Evidence for the holder classification

`ECHO/scripts/gpu_utilization_supplement.py` explicitly describes artificial load, creates random 4096×4096 CUDA tensors, and repeatedly performs torch.mm with a duty controller targeting approximately 88% GPU utilization. It uses no scientific dataset, model training objective or prediction output. Its saved status labels the purpose `artificial_load_not_model_training`. This source and process lineage establish the classification; memory/utilization alone did not.

The parent has an exclusive flock, creates multiprocessing GPU workers, records their GPU assignments, and handles SIGTERM/SIGINT with an event/join cleanup sequence. Its resource_tracker helper is classified resource_monitor and was not touched. Original holder parent PPID is 1; it is not attached to an existing tmux pane. The relevant active restoration mechanism is in the genuine pancancer controller, not an independent holder watchdog. The source search did not establish a separate automatic respawner; absence is not assumed for arbitrary system services.

Pancancer worker/controller source and current logs show real TEA-graph survival training on SURGEN/MBC with UNI2, seeds and PyTorch optimizer/checkpoint logic. Its controller owns worker scheduling and also holds the original holder restoration identities. That is a genuine research process, not an authorized holder-only watchdog to stop.

## Private restoration preservation

Owner-only private directory: `{out/'private'}`.

- `restoration_manifest.json`: original argv and reconstructed launch command, executable, cwd, full private environment, owner, PID/start ticks/start time, parent identity/argv, cgroup, GPU descriptors, log paths, tmux evidence and the current suspension owner.
- `holder_gpu_assignment_supplement.json`: exact visible index/UUID assignment tied to original worker status and verified identities.
- `genuine_controller_holder_state.json`: original PID/start-time suspension record owned by controller 26041.
- `configuration/` and `configuration_manifest.json`: preserved holder and controller sources/configuration/status, relevant log tails with hashes and references to complete logs retained in place.

Private JSON/configuration files have mode 0600; enclosing private directory is 0700. The private directory is ignored by Git. No environment values, passwords or tokens were printed. All new files are under the requested science workspace; no new home-directory files were created.

These records are recovery evidence, **not a claim of an executed/tested replacement launch**. Original scripts/logs under ECHO and pancancer remain untouched. No dummy CUDA holder or duplicate service was created.

## Lifecycle actions and restoration

- Confirmed holders newly suspended/stopped by this task: **none**; five holder processes were already T-stopped by the genuine controller.
- Genuine workloads preserved: controller 26041 and workers 537, 1471, 1917, 3295. Their exact process identities remained present through the audit; no signal was sent.
- Administrative/system/monitoring services stopped: **none**.
- AndroidControl inference/training processes: **none**. Only CPU inspection/report commands ran inside tmux with CUDA_VISIBLE_DEVICES empty.
- Original holders restarted by this task: **none**, because none was stopped here. Original PIDs/start identities and controller restoration ownership remain intact; no duplicates were created.
- Restoration failure from an attempted restart: **none attempted**. The requested state 'holders running again after our experiments' has not been reached: no AndroidControl experiment ran, and genuine training still owns their prior suspension. Do not independently SIGCONT or replace these holders during that run.

## Experiment gates and next steps

The completed canonical dataset remains checkpoint `6d37189251d73eaa51bd217f6f803b0a7525dfc0a2f108c7bddae7fa9dda36bb`: 19 approved groups / 76 instructions / 15 episodes; Task 2 rejected. The sealed dataset and hash evidence are in the prior run `run-20261114T045025Z-47df2e`.

Model destination is `{root/'experiments/remote_a100/runtime/models'}`. The user confirmed the storage location, but no remaining quota capacity or administrator quota output was supplied. Under the existing non-bypassable storage requirement, a path does not establish remaining bytes. Qwen 3B needs **18,258,336,335 bytes** including reserve; all four need **77,031,165,118 bytes**. Shared filesystem free space is not personal/group/fileset quota. No weights were downloaded, no native model smoke test passed, and no metrics or training were produced. A pending request asks for the actual remaining capacity and evidence.

A safe future lifecycle requires both quota/model prerequisites and a holder restoration mechanism no longer owned by active genuine work (for example, the genuine controller completes and performs its own restoration). Reinspect identities, supervision and availability then; use only the original holder service and preserve its exact configuration. Do not interrupt genuine jobs to make this happen. Training remains separately gated and requires explicit confirmation.

The provided `science_cache_env.sh` confines future model/package caches and temporary files to this workspace; it does not alter HOME, download weights, or override any validation gate.

## Attach and log commands

```bash
cd {root}
/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_prepare
tail -n 100 {out}/logs/lifecycle_inspection.log
cat {out}/lifecycle_inspection.exit
```

The inspection job completed with exit 0; existing ac_prepare, ac_download and clinical sessions remain. All evidence and previous experiment runs are preserved.
'''
write('gpu_holder_lifecycle_report.md',text)
write('science_cache_env.sh','''# Source only for future authorized AndroidControl jobs; this does not launch work.
AC_RUNTIME_ROOT=/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/runtime
export HF_HOME="$AC_RUNTIME_ROOT/cache/huggingface"
export HF_HUB_CACHE="$AC_RUNTIME_ROOT/cache/huggingface/hub"
export XDG_CACHE_HOME="$AC_RUNTIME_ROOT/cache/xdg"
export UV_CACHE_DIR="$AC_RUNTIME_ROOT/cache/uv"
export PIP_CACHE_DIR="$AC_RUNTIME_ROOT/cache/pip"
export TORCH_HOME="$AC_RUNTIME_ROOT/cache/torch"
export PYTHONPYCACHEPREFIX="$AC_RUNTIME_ROOT/cache/pycache"
export TMPDIR="$AC_RUNTIME_ROOT/tmp"
mkdir -p "$HF_HOME" "$HF_HUB_CACHE" "$XDG_CACHE_HOME" "$UV_CACHE_DIR" "$PIP_CACHE_DIR" "$TORCH_HOME" "$PYTHONPYCACHEPREFIX" "$TMPDIR"
''')
save('run_status.json',{'at':now,'status':'identified_preserved_no_signals_due_existing_genuine_controller_ownership','holder_parent_pid':39703,'holder_worker_pids':[39706,39707,39708,39709],'genuine_controller_pid':26041,'holders_stopped_by_androidcontrol':[],'holders_restarted_by_androidcontrol':[],'genuine_jobs_interrupted':[],'androidcontrol_cuda_jobs':[],'remaining_issues':['genuine controller owns existing PID/start-time holder restoration','personal/group/fileset available quota bytes not verified'],'storage_location_confirmed':str(root.parent),'quota_capacity_confirmed':False,'home_directory_writes':False})
with (root/'PROJECT.md').open('a') as f:
    f.write(f"\n## {now} — holder lifecycle identification and preservation\n- **Run:** {out.relative_to(root)}; confirmed ECHO artificial-load parent 39703 and workers 39706–39709. All are already SIGSTOP-suspended by genuine pancancer controller 26041; exact PID/start-time ownership verified. Resource tracker 39705 preserved.\n- **Preserved:** Genuine controller and workers 537/1471/1917/3295 remained uninterrupted. No holder/job signals, restarts, CUDA experiments or dummy processes. Terminating holders would break the active genuine controller's PID-bound restore path, so existing relationship remains untouched.\n- **Evidence:** private 0700/0600 restoration argv/environment/config/log records, GPU initial/final measurements, classified processes, gpu_holder_lifecycle_report.md. Added holder-lifecycle-*/private/ Git ignore rule and science-only future cache configuration.\n- **Gates:** User confirmed science storage location but supplied no remaining quota capacity; existing quota gate still blocks weights. Canonical 19-group/76-instruction dataset retained. No metrics/training.\n")
files={str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file() and 'logs' not in p.relative_to(out).parts and p.suffix!='.exit' and p.name!='static_artifact_manifest.json'}
save('static_artifact_manifest.json',{'at':now,'files':files,'scope':'static files; execution logs/exit receipts retained separately'})
print(now,'Lifecycle report complete; private preservation verified; no signals or CUDA experiments',flush=True)
