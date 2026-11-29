# v5 selective per-GPU lease

Added 28 November 2026. v3 (`../v3/`) and the v4 adapter (`../v4_multigpu/`) are unchanged.

## Why

The ECHO holder is one supervisor with one worker per GPU, a singleton lock and no subset mode; if any worker exits, the supervisor stops all four. v3 therefore stops the whole service for every lease, and v4 only fans jobs out inside such a lease. Neither can keep the holder running on GPUs a lease does not use. No later version of the holder exists (same script hash `38c2c348…` as registered on 17 November).

## How

To lend one GPU, v5 sends SIGSTOP to that GPU's holder worker; to give it back, SIGCONT. Nothing else about the holder changes: same supervisor process, same worker processes, same executable, arguments, environment, working directory, GPU assignment and duty controller. The stopped worker keeps its 536 MiB CUDA context and uses no GPU time. v5 never launches a holder process in normal operation, so a duplicate worker cannot arise. If the holder itself dies during a lease, the only relaunch path is v3's exact restore.

v3's README says "SIGSTOP is not used". That was v3's policy for whole-service suspension. Using it per worker is the change the user authorised on 28 November 2026.

## States, per GPU

| State | Meaning |
|---|---|
| `holder_running` | original worker computing; not touched by this lease so far |
| `reserved_for_research` | allocated to this lease: worker stopped, one job of ours on the GPU |
| `restored` | was reserved; worker continued and verified computing |
| `foreign_workload` | a CUDA context that is neither the holder's nor ours is on the GPU: never allocated, nothing signalled |

## Guarantees and how each is enforced

- **Only allocated GPUs are touched.** The spec lists allowed GPUs and a parallelism limit; a GPU is stopped only at the moment a ready job is assigned to it and continued as soon as no ready job needs it.
- **Durable records.** An immutable intent file is written before each SIGSTOP and an immutable receipt after each verified SIGCONT. A suspension is outstanding until a verified receipt names its intent.
- **Signals are identity-checked.** A holder worker is signalled only if PID, start time and boot id match the record. A job process is signalled only if it is in a process group this lease created and carries this lease's `GUI_GPU_LEASE` in its environment. Foreign CUDA processes are never signalled.
- **Owner death.** Jobs run in their own sessions with `PR_SET_PDEATHSIG`; a detached watchdog finishes restoration and retries every 30 s.
- **Idempotent restoration**, serialised by a lock; SIGCONT of a running process is harmless.
- **No conflicting leases.** A GPU-UUID registry (`private/allocations.json`) refuses a new lease while another has anything allocated, and the v3 factory lock is held for the lease's lifetime.
- **Attribution.** Every 5 s `monitor.jsonl` records, per GPU: UUID, utilisation, memory used and memory utilisation, each CUDA process with the party it is attributed to, the holder worker's identity and process state, and the lease state. CUDA PIDs are host PIDs and cannot be mapped to container PIDs on this kernel, so attribution is by the holder context recorded at lease start plus the job launched on that GPU.

## Files

`selective.py` (controller, watchdog, restore, verify), `job_exec.py` (exec wrapper), `test_selective.py` with `fake_holder.py` and `fake_job.py` (synthetic tests), `live_job.py`, `live_observer.py`, `live_validation.py` (live validation), `test_selective.log`.

## Use

```bash
PY=experiments/remote_a100/runtime/review-env/bin/python   # inside tmux, from the repository root
$PY experiments/gui_factory/resource_manager/v5_selective/selective.py run --directory experiments/gui_factory/leases/NAME SPEC.json
$PY experiments/gui_factory/resource_manager/v5_selective/selective.py verify experiments/gui_factory/leases/NAME
$PY experiments/gui_factory/resource_manager/v5_selective/selective.py restore experiments/gui_factory/leases/NAME   # idempotent
```

## Validation (28 November 2026)

Synthetic, CPU only, 14 tests, all passing (`test_selective.log`): one GPU allocated with three holders alive; two GPUs with two alive; release between jobs and hand-over; job failure; timeout; owner killed with SIGKILL and watchdog recovery; owner SIGTERM; repeated restoration with no duplicate holder or worker; a foreign CUDA process present at start, appearing during a job, and appearing before allocation (never signalled in any case); conflicting leases refused; the holder dying during a lease; identity guards against a recycled PID and a process outside the lease.

Live, against the real holder (`experiments/gui_factory/leases/v5-live-validation-20261128a/`), five short leases with an independent 1-second observer: one GPU; two GPUs; job failure; timeout; owner killed. In every case the reserved workers were stopped and resumed, restoration was verified (by the owner in four, by the watchdog in one), the unmodified v3 holder check passed afterwards, and the workers on unallocated GPUs were never stopped (0 of 378 observer samples), kept the same process identity and one CUDA context, and ran at a median 87–90% utilisation.

## Limits

- The stopped worker's 536 MiB stays allocated on a lent GPU.
- Short utilisation dips on all GPUs are normal for this holder under the shared CPU quota (about 12% of its own 5-second heartbeats are below 50% with no research job running); they are not a sign of suspension.
- If the holder supervisor is killed without cleaning up its workers, v3's relaunch refuses to start over the orphans. That case needs a person.
- Not a reboot supervisor: after a host reboot the holder has to be started as before.
