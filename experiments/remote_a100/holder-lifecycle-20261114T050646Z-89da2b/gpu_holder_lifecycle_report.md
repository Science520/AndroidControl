# GPU holder lifecycle report

Run `holder-lifecycle-20261114T050646Z-89da2b`. Read-only inspection completed successfully in persistent `ac_prepare`. **No process was stopped, resumed, terminated or restarted by AndroidControl. No scientific workload was interrupted.**

The original ECHO holder is confirmed, but its supervisor and four GPU workers were already SIGSTOP-suspended by genuine pancancer controller **26041** before this task. Current high GPU utilization belongs to genuine research work, not to those stopped holder workers. The existing controller retains exact holder PID/start-time identities and restores them with SIGCONT in its cleanup path. Killing/restarting the holders would invalidate that original restoration relationship; starting artificial load now would override the genuine controller's suspension. These constraints prevent a safe independent holder shutdown/restart during the current research run. No desired GPU release or completed restoration is claimed.

## Initial and final GPU measurements

Initial query 2026-11-14T05:09:15.418901+00:00; final query 2026-11-14T05:09:17.417551+00:00. Four NVIDIA A100-SXM4-80GB GPUs, 81,920 MiB total each. Measurements can fluctuate with uninterrupted genuine jobs.

| GPU | Initial used | Initial free | Initial utilization | Final used | Final free | Final utilization |
|---|---|---|---|---|---|---|
| 0 | 24626 MiB | 56411 MiB | 94 % | 24626 MiB | 56411 MiB | 94 % |
| 1 | 24664 MiB | 56373 MiB | 93 % | 24664 MiB | 56373 MiB | 93 % |
| 2 | 39522 MiB | 41515 MiB | 98 % | 39522 MiB | 41515 MiB | 97 % |
| 3 | 39524 MiB | 41513 MiB | 88 % | 39524 MiB | 41513 MiB | 98 % |

No holder-memory release occurred because no holder was terminated. SIGSTOP suspends computation but retains CUDA allocations. Each GPU has a 536 MiB NVML process entry consistent with the holder workers, but exact host-to-container PID attribution is not proven; do not claim verified per-holder memory accounting. Roughly 40–55 GiB free device memory is not an idle GPU: genuine training remains active. No inference availability or latency benchmark was established.

## Classified visible processes

All listed processes are owned by UID 19128 (shuhan). T means already stopped; R/S mean running/sleeping at the snapshot. Full redacted argv, cwd, start times, CUDA device descriptors and log paths are in `classified_processes.json`.

| Container PID | Parent | UID | GPU assignment | State | Classification | Role |
|---|---|---|---|---|---|---|
| 537 | 26041 | 19128 | 1 | R | `genuine_training_job` | TEA-graph scientific training worker |
| 1471 | 26041 | 19128 | 3 | R | `genuine_training_job` | TEA-graph scientific training worker |
| 1917 | 26041 | 19128 | 0 | R | `genuine_training_job` | TEA-graph scientific training worker |
| 3295 | 26041 | 19128 | 2 | R | `genuine_training_job` | TEA-graph scientific training worker |
| 26041 | 1 | 19128 | none directly | S | `genuine_training_job` | training controller |
| 39703 | 1 | 19128 | all four | T | `gpu_holder_keepalive` | original holder supervisor |
| 39705 | 39703 | 19128 | none directly | S | `resource_monitor` | multiprocessing resource tracker |
| 39706 | 39703 | 19128 | 0 | T | `gpu_holder_keepalive` | holder CUDA worker |
| 39707 | 39703 | 19128 | 1 | T | `gpu_holder_keepalive` | holder CUDA worker |
| 39708 | 39703 | 19128 | 2 | T | `gpu_holder_keepalive` | holder CUDA worker |
| 39709 | 39703 | 19128 | 3 | T | `gpu_holder_keepalive` | holder CUDA worker |

The holder's saved status binds workers 39706/39707/39708/39709 to visible GPUs 0/1/2/3. Exact current start times match the genuine controller's suspension record. No genuine inference job was identified among these processes. Unknown or inaccessible processes remain untouched.

The ordinary nvidia-smi process table is empty inside this namespace, but compute-app queries expose the following host PIDs. This kernel does not expose NSpid mapping for the inspected processes, and names are [Not Found]. Their namespace correspondence is not guessed:

| NVML host PID | GPU UUID | Memory | Classification at host-PID level |
|---|---|---|---|
| 48325 | GPU-85ad0f3d-6017-50ba-720c-e4016c54ae3b | 536 MiB | `unknown` (host/container PID mapping unverified) |
| 20278 | GPU-85ad0f3d-6017-50ba-720c-e4016c54ae3b | 24076 MiB | `unknown` (host/container PID mapping unverified) |
| 48331 | GPU-2c2a579c-59d7-a2aa-0578-6f9130148c02 | 536 MiB | `unknown` (host/container PID mapping unverified) |
| 124942 | GPU-2c2a579c-59d7-a2aa-0578-6f9130148c02 | 24114 MiB | `unknown` (host/container PID mapping unverified) |
| 48344 | GPU-f88cf351-0ffe-8914-8f5b-657c2f162c8c | 536 MiB | `unknown` (host/container PID mapping unverified) |
| 50071 | GPU-f88cf351-0ffe-8914-8f5b-657c2f162c8c | 38972 MiB | `unknown` (host/container PID mapping unverified) |
| 48345 | GPU-ba0fee6a-6a1f-6333-652f-c0c2b63e274d | 536 MiB | `unknown` (host/container PID mapping unverified) |
| 124497 | GPU-ba0fee6a-6a1f-6333-652f-c0c2b63e274d | 38974 MiB | `unknown` (host/container PID mapping unverified) |

## Evidence for the holder classification

`ECHO/scripts/gpu_utilization_supplement.py` explicitly describes artificial load, creates random 4096×4096 CUDA tensors, and repeatedly performs torch.mm with a duty controller targeting approximately 88% GPU utilization. It uses no scientific dataset, model training objective or prediction output. Its saved status labels the purpose `artificial_load_not_model_training`. This source and process lineage establish the classification; memory/utilization alone did not.

The parent has an exclusive flock, creates multiprocessing GPU workers, records their GPU assignments, and handles SIGTERM/SIGINT with an event/join cleanup sequence. Its resource_tracker helper is classified resource_monitor and was not touched. Original holder parent PPID is 1; it is not attached to an existing tmux pane. The relevant active restoration mechanism is in the genuine pancancer controller, not an independent holder watchdog. The source search did not establish a separate automatic respawner; absence is not assumed for arbitrary system services.

Pancancer worker/controller source and current logs show real TEA-graph survival training on SURGEN/MBC with UNI2, seeds and PyTorch optimizer/checkpoint logic. Its controller owns worker scheduling and also holds the original holder restoration identities. That is a genuine research process, not an authorized holder-only watchdog to stop.

## Private restoration preservation

Owner-only private directory: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/holder-lifecycle-20261114T050646Z-89da2b/private`.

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

Model destination is `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/runtime/models`. The user confirmed the storage location, but no remaining quota capacity or administrator quota output was supplied. Under the existing non-bypassable storage requirement, a path does not establish remaining bytes. Qwen 3B needs **18,258,336,335 bytes** including reserve; all four need **77,031,165,118 bytes**. Shared filesystem free space is not personal/group/fileset quota. No weights were downloaded, no native model smoke test passed, and no metrics or training were produced. A pending request asks for the actual remaining capacity and evidence.

A safe future lifecycle requires both quota/model prerequisites and a holder restoration mechanism no longer owned by active genuine work (for example, the genuine controller completes and performs its own restoration). Reinspect identities, supervision and availability then; use only the original holder service and preserve its exact configuration. Do not interrupt genuine jobs to make this happen. Training remains separately gated and requires explicit confirmation.

The provided `science_cache_env.sh` confines future model/package caches and temporary files to this workspace; it does not alter HOME, download weights, or override any validation gate.

## Attach and log commands

```bash
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_prepare
tail -n 100 /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/holder-lifecycle-20261114T050646Z-89da2b/logs/lifecycle_inspection.log
cat /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/holder-lifecycle-20261114T050646Z-89da2b/lifecycle_inspection.exit
```

The inspection job completed with exit 0; existing ac_prepare, ac_download and clinical sessions remain. All evidence and previous experiment runs are preserved.
