# GPU restoration report (cross-condition evaluation)

Checked on 26 November 2026 at 16:06 UTC. **Both leases released on their own, the original ECHO holder is running on all four GPUs, and `verify_restoration.py` passes for both.** Nothing was restored by hand and no receipt was edited.

## Leases

| Lease | Holder suspended (UTC) | Restored and verified | Duration | Jobs | Child exit | Watchdog | `verify_restoration.py` |
|---|---|---|---|---|---|---|---|
| `crosscond-smoke-20261126` | 07:50:32 | 08:02:42 | 12 min | 9, all exit 0 | 0 | restoration complete | pass |
| `crosscond-full-20261126` | 08:05:07 | 11:26:18 | 3 h 21 min | 30, all exit 0 | 0 | restoration complete, 11:26:22 | pass |

Holder downtime for this experiment: 3 h 33 min. The full lease had an 8-hour timeout and each job a 3-hour timeout; none was reached. The holder was up for the 2.5 minutes between the two leases and was verified before the second was acquired.

## Lifecycle checks for the full lease

- **Before:** one ECHO supervisor with four workers, 545 MiB per GPU.
- **Lease:** unmodified Resource Manager v3 (controller hashes unchanged) covering the four GPU UUIDs, with the v4 adapter as its single child.
- **Jobs:** 30 processes, one checkpoint each, one GPU visible to each. In 395 GPU samples no GPU had more than one compute process and no process appeared on a GPU without an assigned job.
- **No violations, no timeouts, no refused GPUs.** The adapter reported all jobs succeeded and all process groups gone at 11:25:35.
- **Release:** 11:25:37. **Supervisor relaunched:** 11:25:37. **Verified:** 11:26:18.

## Current state

- One supervisor, PID 4388, started 11:25:37, parent PID 1; command `python3.13 -u scripts/gpu_utilization_supplement.py`; working directory the ECHO repository. No duplicate.
- Four workers as its children (plus Python's multiprocessing resource tracker), one per GPU, 545 MiB each, 84–87% utilisation.
- No research process of any kind: no `cross_eval`, `multi_child`, lease or training process.
- Pancancer jobs are CPU-only here and were not signalled. Label Studio was not touched.
- No lease directory on the machine lacks a restoration report.

## Resource use

| | Value |
|---|---|
| Generations | 42,390 |
| Peak GPU memory per process | 7.2–7.3 GiB (PyTorch), 8.4 GiB (nvidia-smi) |
| Mean GPU utilisation per job | 17–37% |
| `generate()` time | 0.90 s per example |

As in training, the GPUs were under-used because generation is limited by CPU under the shared 60-core quota. The holder itself runs at about 88%.

## Integrity of existing artefacts

Adapter, config and stored-prediction hashes under `lora/` were recorded before the smoke test and re-checked after the full run: unchanged. All outputs of this experiment are under `cross_condition/`.
