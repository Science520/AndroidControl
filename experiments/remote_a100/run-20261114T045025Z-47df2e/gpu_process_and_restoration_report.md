# GPU inventory and preservation

No GPU process was stopped, paused, restarted or launched by this run. No existing tmux session was killed. The storage gate blocks model transfer and GPU experiments, so resource interruption is unnecessary. Restoration is not applicable to this run; this is not a claim of a performed restoration.

Four NVIDIA A100-SXM4-80GB devices are visible, driver 550.54.14. GPU inventory, UUIDs, memory/utilization and compute PID queries are in gpu_inventory.json and gpu_process_state_verification.json. nvidia-smi's ordinary process table is empty, while --query-compute-apps exposes eight host PIDs with names [Not Found]. Container /proc PIDs differ; do not send signals using unverified host-to-container mappings.

| Container PID | UID | Parent | CUDA_VISIBLE_DEVICES | Current state | Classification |
|---|---|---|---|---|---|
| 537 | 19128 | 26041 | 1 | R | genuine pancancer training worker |
| 1471 | 19128 | 26041 | 3 | R | genuine pancancer training worker |
| 1917 | 19128 | 26041 | 0 | R | genuine pancancer training worker |
| 3295 | 19128 | 26041 | 2 | R | genuine pancancer training worker |
| 26041 | 19128 | 1 | see parent/worker device records | no current CUDA FD row | pancancer controller (no CUDA descriptor) |
| 39703 | 19128 | 1 | see parent/worker device records | T | ECHO original artificial-load holder supervisor |
| 39705 | 19128 | 39703 | see parent/worker device records | no current CUDA FD row | ECHO holder multiprocessing helper/worker |
| 39706 | 19128 | 39703 | see parent/worker device records | T | ECHO holder multiprocessing helper/worker |
| 39707 | 19128 | 39703 | see parent/worker device records | T | ECHO holder multiprocessing helper/worker |
| 39708 | 19128 | 39703 | see parent/worker device records | T | ECHO holder multiprocessing helper/worker |
| 39709 | 19128 | 39703 | see parent/worker device records | T | ECHO holder multiprocessing helper/worker |

`gpu_process_inventory.json` contains redacted command lines, cwd, start time, parent, device descriptors and log locations. Full original argv/environment/parent command are in owner-only private/process_restart_snapshots.json; these are captured evidence, not a validated executable restart procedure. The supplemental FD scan records every process whose GPU device descriptors were readable, plus permission/visibility limitations. Ownership cannot be inferred solely from nvidia-smi.

## Inspected mechanisms and future safeguards

- Pancancer uses PyTorch/AdamW. training.fit saves model, optimizer, epoch, history, RNG and signature at configured checkpoint intervals (epoch 1, every 5 epochs and requested milestones), using a temporary file then replacement. Worker training resumes a signature-matching checkpoint and skips verified completed folds. No worker save-on-signal handler was found in the inspected worker/training code; interruption between checkpoints can lose in-progress work. Current checkpoint paths/identity and all preserved outputs must be rechecked before any future stop.
- The controller owns worker scheduling and can replace exited jobs. Its SIGTERM/SIGINT handler enters cleanup; its own stop_children escalates to SIGKILL after 20 seconds. Do not treat that controller implementation as a verified safe checkpoint action. Any authorized future interruption must preserve original configuration, checkpoint state, logs and restart records and account for its supervisor behavior first.
- ECHO scripts/gpu_utilization_supplement.py explicitly implements artificial load, not training. Parent PID 39703 spawns per-GPU workers, has SIGTERM/SIGINT cleanup, and holds an exclusive flock. This identifies the original designated holder implementation; no substitute holder is needed or permitted.
- Pancancer's gpu_holders.suspended_holders uses SIGSTOP/SIGCONT for the original holder. A stopped process can retain CUDA memory. Existing suspension belongs to that controller; this run must not override it or claim those allocations were released. Read recorded states: T means already stopped, R/S means running/sleeping. No signals were sent by AndroidControl.
- Before future GPU work, recheck all process identities and allocation/scheduler requirements. No squeue/sinfo/qstat/bjobs client is available; absence does not prove allocation policy. The user states exclusive allocation, but no GPU workload was launched to exercise it.
- Future restoration must identify the exact original holder process by PID/start time or its recorded launch/configuration, check the lock and process/service state to avoid duplicates, restore original GPU assignments, and verify final CUDA context release and nvidia-smi. If a training session is stopped under authorization, retain its distinct resume procedure; never relabel it as a holder.
