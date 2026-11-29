# GPU restoration: final report for 28 November 2026

**State at 16:08 UTC: one ECHO supervisor (PID 4147) and its four workers (PIDs 4152–4155), one per GPU, 545 MiB each, 84–90% utilisation. These are the same five processes that were running before today's stage-3 leases; the holder was not stopped or relaunched at any point after 08:21. No research process is running and no GPU is allocated.**

The morning's two whole-service leases (format-shift control, under v3) are reported in `GPU_restoration_report.md`. This file covers everything since.

## What changed in how GPUs are leased

**Audit.** The holder script is unchanged since it was registered (same hash `38c2c348…`); no later version exists. It is one supervisor with one worker per GPU, a singleton lock and no subset mode, and it shuts all four workers down if any one exits. The v3 controller therefore stops the whole service for every lease, and the v4 adapter only spreads jobs inside such a lease. Neither could meet the requirement that unallocated GPUs keep their holder.

**New controller** (`experiments/gui_factory/resource_manager/v5_selective/`, documented in its `README.md`). To lend one GPU it pauses that GPU's own holder worker with SIGSTOP and resumes it with SIGCONT. The supervisor, the other workers, the executable, arguments, environment, working directory, GPU assignment and target utilisation are untouched, because nothing is restarted. v5 never launches a holder process in normal operation, so two workers cannot compete for a GPU. v3 and v4 are unmodified.

One consequence to know: a paused worker keeps its 536 MiB on the lent GPU.

## Validation before production

| Stage | Result |
|---|---|
| Synthetic lifecycle tests, CPU only (`test_selective.log`) | 14 of 14 pass |
| Live tests on the real holder (`leases/v5-live-validation-20261128a/`) | 5 of 5 pass |

The synthetic tests cover your ten cases: one GPU allocated with three holders alive; two with two alive; normal completion; job failure; timeout; lease owner killed; watchdog recovery; repeated restoration and no duplicate worker; a foreign CUDA process never signalled (present at start, appearing during a job, appearing before allocation). Four more cover hand-over between jobs, conflicting leases, the holder dying mid-lease, and identity guards.

Live tests, with an independent observer sampling once a second:

| Test | GPUs lent | Restored by | Worker paused for | Unallocated workers ever paused |
|---|---|---|---|---|
| One GPU | 3 | owner | 83 s | never |
| Two GPUs | 0, 1 | owner | 41 s, 43 s | never |
| Job failure (exit 3; dependent job cancelled) | 2 | owner | 25 s | never |
| Timeout (40 s limit) | 1 | owner | 47 s | never |
| Owner killed with SIGKILL mid-job | 0 | **watchdog** | 22 s | never |

After each, the unmodified v3 holder check passed and the supervisor and worker identities were unchanged.

**One correction to my own test.** The live driver first printed "NOT ALL PASSED". Its check required utilisation on untouched GPUs never to dip. That was wrong: the holder's own log shows it below 50% in about 12% of its 5-second heartbeats with no research job running, because other jobs saturate the shared CPU quota. I re-analysed against that baseline and kept both files (`summary.json`, `summary_reanalysis.json`). On untouched GPUs: paused in 0 of 378 samples, one CUDA context, same identity, median utilisation 87–90%, dip rate at or below baseline.

## Production leases

| Lease | Lease id | Acquired – restored (UTC) | Pauses | Verified resumes | Outstanding | Restored by | v3 check after |
|---|---|---|---|---|---|---|---|
| `ctx-smoke-20261128` | in `lease.json` | 09:20:44 – 09:26:50 | 2 | 2 | 0 | owner | passed |
| `ctx-smoke-20261128b` | in `lease.json` | 09:28:14 – 09:30:06 | 2 | 2 | 0 | owner | passed |
| `ctx-main-20261128` | in `lease.json` | 09:30:24 – 16:07:27 | 5 | 5 | 0 | owner | passed |

`selective.py verify` exits 0 for all three. No anomaly was recorded in any of them. Every pause has an intent record written before the signal and a receipt written after the worker was seen computing again.

### Per-GPU record, main lease

| GPU | Paused (UTC) | Hours lent |
|---|---|---|
| 0 | 09:30:27 – 16:07:19 | 6.61 |
| 1 | 09:30:29 – 14:59:23, then 15:15:50 – 16:03:16 | 6.27 |
| 2 | 09:30:32 – 15:36:35 | 6.10 |
| 3 | 09:30:35 – 15:01:55 | 5.52 |

All four GPUs were lent for most of the lease because four jobs were ready the whole time. A GPU passed directly from one job to the next 13 times without waking its worker in between. Each GPU went back to its worker as soon as no job was ready for it; GPU 1 was returned at 14:59, lent again at 15:16 when the last training run finished and its evaluations became ready, and returned again at 16:03.

In both smoke leases GPUs 2 and 3 were never lent.

## Proof that unallocated holders were never suspended

Two independent records agree.

1. **The controller's own 5-second monitor** (`monitor.jsonl` in each lease; 4,609 samples in all, longest gap 8.7 s). In every sample where a GPU was not reserved, its holder worker was alive and not paused: 0 exceptions in 1,529 such GPU-samples (148 + 53 + 1,328). Every CUDA process in every sample is attributed either to the holder worker or to the job running on that GPU; none is unattributed.
2. **A separate observer process** that does not read the controller's state (`leases/observers/ctx-20261128.observer.jsonl`; 4,887 samples from 09:20:44 to 16:08:21, longest gap 6.5 s). It saw a paused worker in 17,799 GPU-samples, and every one falls inside a recorded pause interval for that GPU. Outside those intervals it saw 1,713 GPU-samples and no paused worker. It saw exactly one supervisor in every sample and the same four worker identities throughout.

The monitor records, per GPU and sample: UUID, utilisation, memory used and memory utilisation, each CUDA process with its attribution, the holder worker's identity and process state, the owner, and the lease state.

Limit of the attribution: on this kernel the PIDs reported by the GPU driver cannot be mapped to PIDs inside the container. The holder's CUDA context on each GPU is therefore identified by the PID recorded at lease start (unchanged all day: 93171, 93176, 93177, 93178), and a job's context by its appearing on the GPU that job was given.

## Utilisation is not research

While lent, the GPUs ran at 22% on average; the jobs are CPU-bound. The 85–90% seen on a GPU that is with the holder is artificial load. Neither figure measures useful research computation.

## Anomalies

- Stage-3 leases under v5: none.
- Earlier today, under v3: the controller's own check timed out after the 95-minute format-shift lease and the watchdog completed the verification. Both events are recorded in `GPU_restoration_report.md`. Under v5 this cannot recur in the same way, because the holder is not relaunched.

## Not done

- No Pancancer process was signalled. No foreign CUDA process appeared on any GPU during the leases.
- No lease file, receipt or holder state was edited by hand.
- Historical receipts are untouched.
