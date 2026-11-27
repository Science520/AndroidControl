> Superseded by `gpu_restoration_final_report.md` (26 November). The lease shown as running below released and was verified at 17:57:32 UTC on 25 November.

# GPU restoration report

Every lease used the unmodified Resource Manager v3 controller. Restoration was done by the controller or its watchdog in every case; nothing was restored, deleted or edited by hand. All times are UTC on 25 November 2026.

| Lease | Purpose | Holder suspended | Restored and verified | Child exit | `verify_restoration.py` |
|---|---|---|---|---|---|
| `reassessment-20261125a` | Probe ladder (1 GPU used) | 08:17:59 | 08:56:28 | 0 | pass |
| `reassessment-20261125b` | Agreement-only control (1 GPU used) | 09:16:29 | 09:34:31 | 0 | pass |
| `multigpu-validation-20261125a` | Live adapter test, one job fails by design | 09:36:29 | 09:38:24 | 1 (intended) | pass |
| `multigpu-validation-20261125b-ownercrash` | Live test: lease owner killed mid-run | 09:39:24 | 09:40:05, by the watchdog | none recorded (owner killed) | pass |
| `masked-input-seed1-20261125` | Seed-1 LoRA runs, zero-shot baselines, label seeds (4 GPUs) | 09:41:29 | 12:11:16 | 0 | pass |
| `masked-input-seeds23-20261125` | Seeds 2–3 and goal-only diagnostic (4 GPUs) | 12:13 | **running: holder currently suspended** | – | pending |

## State after the most recent completed lease (`masked-input-seed1-20261125`)

Checked at 12:11:39, after the controller's own verification:

- Our processes: none left (no `train_masked`, `natural_audit`, `multi_child` or lease process). The adapter's `result.json` reports all eight jobs exited 0 and all process groups gone.
- ECHO holder: one supervisor (`scripts/gpu_utilization_supplement.py`, new PID 78331) with four workers, one per GPU, 545 MiB each, 44–88% utilisation, heartbeat present. No duplicate supervisor.
- GPU isolation during the lease: in 294 samples, no GPU ever had more than one compute process, and no process appeared on a GPU without a job of ours assigned to it.
- Pancancer jobs are CPU-only on this host and were not signalled at any point. Our jobs ran with two CPU threads each.

Each lease directory under `experiments/gui_factory/leases/` holds the immutable original-state manifest (`original_state.json`, `holder-original.json`, `lease.json` + `lease.sha256`), the restoration receipt (`restoration_report.json`, `holder-verification-*.json`) and, for multi-GPU leases, `multi_child/` with per-job identity, GPU UUID, exit status, log and GPU samples.

## Holder downtime

About 3 h 29 min so far today across the five completed leases, of which 2 h 30 min was the seed-1 lease. The running lease is expected to add 4.5–5 hours.

## Inefficiency to know about

Training is limited by CPU image preprocessing under the 60-core quota shared with the Pancancer jobs, so the leased GPUs averaged 22–32% utilisation and 11–14 GiB of 80. The ECHO holder itself runs at about 88%. More jobs per GPU would fit in memory but would compete for the same CPU cores.
