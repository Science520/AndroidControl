# GPU restoration report: stage 3

28 November 2026, 08:31 UTC. Two research leases were taken today, both through Resource Manager v3 with the v4 multi-GPU adapter, both in tmux. **The ECHO holder is running and verified on all four GPUs. No research process is running.**

## Current state (checked 08:23 and again 08:30 UTC)

- One supervisor (`scripts/gpu_utilization_supplement.py`, PID 4147) with four workers (PIDs 4152–4155), one per GPU.
- 545 MiB per GPU, one CUDA context per GPU, utilisation 85–94% against the 88% target.
- No evaluation, training, adapter or lease-controller process alive.
- `verify_restoration.py` exits 0 for both leases.

## The two leases

| Lease | Acquired | Released | Holder verified | Holder down | Jobs | Holder before → after |
|---|---|---|---|---|---|---|
| `formatshift-smoke-20261128` | 06:40:08 | 06:44:19 | 06:44:53 | 4.7 min | 4 of 4 exit 0 | PID 79988 → 130121 |
| `formatshift-full-20261128` | 06:46:42 | 08:21:51 | 08:23:17 | 96.6 min | 12 of 12 exit 0 | PID 130121 → 4147 |

Every job's process identity (PID, start time, boot id, GPU) is recorded in `multi_child/*.identity.json`. All process groups were gone before release. No Pancancer process was signalled; none was on the GPUs during either lease.

## One anomaly in the second lease

The restoration succeeded, but not through the usual path, and the record should say so.

1. At 08:21:51 the controller released the lease and relaunched the holder once, from the recorded profile (one `holder-launch-*.json`; no duplicate holder).
2. The controller then checks the holder for about a minute. This time the holder's workers needed 70 seconds to allocate memory and start computing (25 s and 35 s after the two previous leases). The controller's check ran out first and it exited with `RuntimeError: holder not verified: unexpected per-device memory`. The GPUs showed 0 MiB at that moment, not a foreign workload.
3. The watchdog, which exists for this case, verified the holder at 08:23:17 and wrote `restoration_report.json` (`verified: true`, `original_holders_restored: true`).
4. I then ran `verify_restoration.py` (exit 0) and checked the processes and memory directly.

Consequences: the holder was restored by the controller's own launch and verified by the watchdog and by the verifier. The lease directory has no `released.json`, because the controller exited before writing it. I did not edit, add or delete anything in the lease directory, and I did not change the controller.

The likely reason for the slow start is CPU contention: load average was 54–63 on a 60-core quota and the cgroup has been throttled in about 10% of scheduler periods. I did not confirm this further.

**Risk for the next leases.** The same timeout can recur after a long training lease. The watchdog covered it here. Lengthening the controller's check window would remove the false error, but that is a change to the validated controller and is yours to decide; I have not made it.

## Checks after the run

| Check | Result |
|---|---|
| Nine checkpoints byte-identical to the phase-0 audit | yes |
| Earlier prediction files (cross-condition and wrong-instruction runs) unchanged | yes, combined hash identical to the one taken before the smoke lease |
| Frozen code hashes match the plan | yes |
| Test split, sealed pilot, Label Studio, Projects 1–13 | not touched |
| Downloads | none of data or models; ten arXiv pages fetched directly, without a proxy |
