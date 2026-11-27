# GPU restoration: final report

Checked on 26 November 2026 at 07:14–07:20 UTC. **The original ECHO holder is running on all four GPUs and `verify_restoration.py` passes for every lease.** No recovery action was needed: the last lease had already released and restored the holder on its own at 17:57 UTC on 25 November. I launched nothing and signalled nothing.

## What happened to lease `masked-input-seeds23-20261125`

| Event | Time (UTC, 25 Nov) |
|---|---|
| Lease created (owner PID 78483, watchdog PID 78492) | 12:11:55 |
| ECHO holder suspended | 12:12:01 |
| Adapter started as the single lease child (PID 78505) | 12:12:03 |
| Last job finished; adapter wrote `result.json`, all jobs succeeded, all process groups gone | 17:56:44 |
| GPU lease released | 17:56:49 |
| ECHO supervisor relaunched (PID 89831) | 17:56:49 |
| Holder verified; `restoration_report.json` and `released.json` written, child exit code 0 | 17:57:32 |
| Watchdog logged "restoration complete" and exited | 17:57:36 |

The lease ran 5 h 45 min against a timeout of 8 h. It ended about an hour later than my 17:00 estimate because the second job in each GPU queue ran about 40% slower than the first (roughly 2.7 h against 1.95 h), and both goal-only runs on GPU 3 were slow. No job hit its 4.5-hour timeout. The owner, adapter and watchdog processes have all exited, and no job process group remains.

## Current holder state

- **Supervisor:** one process, PID 89831, running since 17:56:49 on 25 November, parent PID 1. No duplicate.
- **Executable and arguments:** `anaconda3/bin/python3.13 -u scripts/gpu_utilization_supplement.py`, identical to the captured original.
- **Working directory:** `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/ECHO`, identical to the original.
- **Environment:** identical to the captured original (every variable compared).
- **Script hash:** `38c2c348…`, identical to the hash captured before suspension.
- **Workers:** four children of the supervisor (PIDs 89834–89837) plus Python's multiprocessing resource tracker; one worker on each of the four GPU UUIDs.
- **GPU memory:** 545 MiB on each GPU.
- **Utilisation:** 85–87% at the time of the check.
- **Heartbeat:** the supervisor's log was written 1 second before the check.
- **Research CUDA processes:** none. No `train_masked`, `multi_child`, lease or probe process exists.
- **Pancancer jobs:** never signalled. They are CPU-only on this host.
- **Label Studio:** responding on port 8080; not touched.

## All leases

| Lease | Holder suspended | Restored and verified | Child exit | `verify_restoration.py` |
|---|---|---|---|---|
| `reassessment-20261125a` | 08:17:59 | 08:56:28 | 0 | pass |
| `reassessment-20261125b` | 09:16:29 | 09:34:31 | 0 | pass |
| `multigpu-validation-20261125a` | 09:36:29 | 09:38:24 | 1 (intended test failure) | pass |
| `multigpu-validation-20261125b-ownercrash` | 09:39:24 | 09:40:05, by the watchdog | none (owner killed as the test) | pass |
| `masked-input-seed1-20261125` | 09:41:29 | 12:11:16 | 0 | pass |
| `masked-input-seeds23-20261125` | 12:12:01 | 17:57:32 | 0 | pass (re-run 26 Nov 07:14) |

No lease directory lacks a restoration report. Total holder downtime on 25 November was about 9 h 14 min, of which 8 h 15 min was the two training leases. No receipt was written or edited by hand; the v3 controller files are unchanged (hashes `3cde2dc0…` and `124d8de4…`).

## During the last lease

In 679 GPU samples, no GPU had more than one compute process and no process appeared on a GPU without one of our jobs assigned. Mean GPU utilisation per job was 18–28% and peak memory 10.3–15.0 GiB of 80: training is limited by CPU image preprocessing under the shared 60-core quota. That is a real cost of these runs, since the holder itself runs at about 88%.
