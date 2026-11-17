# Remote environment verification

Observed on Linux host `dsw-35068-7c896fb5c6-4n5fz`, not the Mac. Ubuntu 22.04.4 userspace; kernel 3.10.0-1160.el7.x86_64. UID/GID 19128 (shuhan). See `evidence/environment_initial.txt` for raw checks.

Four NVIDIA A100-SXM4-80GB devices are visible. NVIDIA-SMI reports driver 550.54.14 and CUDA capability 12.6; this is not an installed PyTorch/CUDA runtime validation. Initial memory usage was 51,238 / 24,162 / 35,608 / 39,510 MiB, with 92–98% utilization. No GPU was allocated to this task. NVIDIA-SMI's process table is empty despite active utilization, consistent with limited container process visibility; ownership cannot be inferred from that table.

The filesystem reports about 85 TiB free shared space; RAM reports about 1.8 TiB available. No quota, Slurm, PBS, Lustre-quota, Spectrum-Scale-quota or BeeGFS CLI was found in PATH. User quota and cluster allocation policy remain unconfirmed. Four active pancancer training workers explicitly use GPUs 1,3,2,0. ECHO PID 39703 and children run `gpu_utilization_supplement.py`; this is NOT confirmed as the designated holder service. All were left running. Exact scoped observations: `evidence/gpu_process_observations.json`.

The copied `.venv` targets macOS and remains unchanged. A separate Linux Python 3.12.12 environment at `experiments/remote_a100/runtime/review-env` runs Label Studio 1.23.2 and SDK 2.1.2. Actual dependencies are recorded in `review-environment.freeze.txt`. Baseline: 40 tests passed; reconciliation suite: 43 passed; downloader tests: 4 passed separately. Inference dependencies are NOT installed or smoke validated; proposed pins are marked unvalidated.

Original state was copied with SQLite online backup into an isolated runtime; database integrity passed. Old projects and credentials remain private. The active service uses the copied database and binds only to 127.0.0.1:8080 inside `ac_prepare:review_service`. Service process PID at report time: 118656. No Mac file was accessed or overwritten.

Persistent sessions at report time:
```
ac_prepare:bash pid=118652 command=bash
ac_prepare:review_service pid=118656 command=python
ac_prepare:reports pid=121241 command=bash
clinical:node pid=75311 command=node
```

No `ac_download`, `ac_eval` or `ac_train` session was created because those phases were not ready. tmux survives SSH disconnect and Mac shutdown, not server reboot/eviction. If the cluster requires scheduler allocation, obtain it before any GPU work.

Final device snapshot:
```
Fri Nov 13 16:13:02 2026       
+-----------------------------------------------------------------------------------------+
| NVIDIA-SMI 550.54.14              Driver Version: 550.54.14      CUDA Version: 12.6     |
|-----------------------------------------+------------------------+----------------------+
| GPU  Name                 Persistence-M | Bus-Id          Disp.A | Volatile Uncorr. ECC |
| Fan  Temp   Perf          Pwr:Usage/Cap |           Memory-Usage | GPU-Util  Compute M. |
|                                         |                        |               MIG M. |
|=========================================+========================+======================|
|   0  NVIDIA A100-SXM4-80GB          Off |   00000000:4D:00.0 Off |                    0 |
| N/A   41C    P0            189W /  400W |   51244MiB /  81920MiB |     95%      Default |
|                                         |                        |             Disabled |
+-----------------------------------------+------------------------+----------------------+
|   1  NVIDIA A100-SXM4-80GB          Off |   00000000:89:00.0 Off |                    0 |
| N/A   39C    P0            160W /  400W |   24440MiB /  81920MiB |     93%      Default |
|                                         |                        |             Disabled |
+-----------------------------------------+------------------------+----------------------+
|   2  NVIDIA A100-SXM4-80GB          Off |   00000000:8E:00.0 Off |                    0 |
| N/A   36C    P0            216W /  400W |   35614MiB /  81920MiB |     94%      Default |
|                                         |                        |             Disabled |
+-----------------------------------------+------------------------+----------------------+
|   3  NVIDIA A100-SXM4-80GB          Off |   00000000:AD:00.0 Off |                    0 |
| N/A   34C    P0            134W /  400W |   39518MiB /  81920MiB |     86%      Default |
|                                         |                        |             Disabled |
+-----------------------------------------+------------------------+----------------------+
                                                                                         
+-----------------------------------------------------------------------------------------+
| Processes:                                                                              |
|  GPU   GI   CI        PID   Type   Process name                              GPU Memory |
|        ID   ID                                                               Usage      |
|=========================================================================================|
+-----------------------------------------------------------------------------------------+
```
