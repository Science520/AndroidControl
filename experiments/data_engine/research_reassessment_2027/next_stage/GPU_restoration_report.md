# GPU restoration report (27 November 2026)

**Both GPU leases of this stage released through the official controller, the original ECHO holder was restored by the controller each time, and `verify_restoration.py` passes for both.** Checked at 10:42 UTC. Nothing was restored by hand, no receipt was edited, no substitute load was run, and no Pancancer process was signalled.

## Leases

| Lease | Purpose | Holder suspended (UTC) | Restored and verified | Downtime | Jobs | Child exit | Watchdog | `verify_restoration.py` |
|---|---|---|---|---|---|---|---|---|
| `wronginstr-smoke-20261127` | smoke test, 360 generations | 08:58:48 | 09:04:08 | 5 min 20 s | 4, all exit 0 | 0 | restoration complete 09:04:11 | pass |
| `wronginstr-full-20261127` | full run, 14,490 generations | 09:08:16 | 10:29:32 | 81 min 16 s | 9, all exit 0 | 0 | restoration complete 10:29:35 | pass |

Total holder downtime today: 86 min 36 s. The holder ran, and was verified, for the four minutes between the two leases.

## Before each lease

`nvidia-smi` showed only the four ECHO workers (545 MiB each); the supervisor's identity was recorded by the controller in `holder-original.json`; every earlier lease had a restoration report; no other CUDA process existed.

## During the full lease

- Unmodified Resource Manager v3 (`lease.py` hash `3cde2dc0…`) with the v4 adapter (`multi_child.py` hash `6efb3a15…`) as its single child, covering the four GPU UUIDs.
- Nine processes, one checkpoint each, one GPU visible to each, in persistent tmux session `wi_full`, with a separate log and identity file per job.
- 158 GPU samples: never more than one compute process per GPU, never a process on a GPU without an assigned job.
- No timeout (lease 4 h, jobs 3 h), no violation, no refused GPU. The adapter reported all jobs succeeded and all process groups gone at 10:28:34.

## Restored holder, checked against the captured original

| Check | Result |
|---|---|
| Supervisors running | one, PID 79988, started 10:28:37, parent PID 1 |
| Command line | identical to the original (`python3.13 -u scripts/gpu_utilization_supplement.py`) |
| Working directory | identical (the ECHO repository) |
| Environment | identical, every variable |
| Script hash | identical |
| Workers | four children plus Python's resource tracker; one worker per original GPU UUID |
| GPU memory | 545 MiB on each of the four GPUs; 86–89% utilisation |
| Duplicate holder | none |
| Research processes | none (no inference, training, adapter or lease process) |

## Resource notes

- Peak GPU memory per inference process: 8.4 GiB of 80. Mean GPU utilisation per job: 21–30%.
- I did not raise concurrency above one process per GPU. Before the run, the host's CPU quota (60 cores, shared) showed throttling in about 8% of scheduler periods, and generation is CPU-limited; more processes would have slowed every job and the Pancancer jobs on the same quota.
- Measured throughput: 0.995 s per generation; 81 minutes for 14,490 generations on four GPUs.

## Not a GPU matter, recorded for completeness

While restarting the dataset download I ran a process-kill pattern that also matched my own shell. It ended the download session and my command; the downloads are resumable and continued from where they stopped. The GPU lease and its tmux session were not touched.
