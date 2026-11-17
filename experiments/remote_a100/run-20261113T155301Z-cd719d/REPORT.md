# Remote A100 experiment — preparation complete, experiments blocked

Run `run-20261113T155301Z-cd719d`. This is a verified preparation and human-review handoff, not a completed model experiment.

| Outcome | Observed status |
|---|---|
| Human-approved groups | 0 |
| Actual evaluated groups | 0 |
| Review project | [Project 6](http://127.0.0.1:8080/projects/6/data/) — 20 tasks awaiting individual decisions |
| Source drift | Tasks 4, 5, 6, 9, 13; exact historical/current versions preserved |
| Original files | 7,374 hash-checked, zero changes |
| Existing tests before changes | 40 passed |
| Tests after reconciliation | 43 passed |
| Downloader integrity/quota tests | 4 passed |
| Models downloaded | None; all four pinned public metadata records verified |
| Models completing inference | None |
| Measured metrics | N/A; `metrics.json` contains null values |
| Training | Not run; prerequisite experiment and human review incomplete |
| Hypothesis | Untested |

## Required human actions

1. Open Project 6 on the remote Label Studio service (forward remote port 8080). Personally inspect each screenshot, the frozen/current/working versions and proposals. Choose the matching source version or manual_reconciliation, record the reason, select self_review, choose approved/needs_review/needs_context/rejected, then Submit. Task 2 stays rejected unless you explicitly record new evidence and change your decision. The application credentials are in the private copied `runtime/review/state/credentials.json`; they were not printed or committed.
2. Identify the exact designated GPU holder service/PIDs and allocated GPUs. The four GPUs currently have active pancancer workloads. ECHO PID 39703 is a candidate utilization process, not a confirmed designated holder. No current process was signaled.
3. Confirm remaining quota for the model destination. Selected pinned model files total 66.29 GB; the downloader requires an additional 10 GiB reserve. The shared filesystem's free space does not establish user quota.

Then run the guarded completion command in `OPERATIONS.md`. It refuses missing decisions and makes a new checkpoint/export; it never automatically starts evaluation or training.

## Resource accounting

No holders were paused; no GPU was allocated; no inference/training PID was started; no GPU process was stopped; no holders were restarted. Restoration was unnecessary because resource state was never changed. Recorded candidate processes were rechecked by PID/UID/start time; see `gpu_resource_report.json`. Final raw GPU output is `evidence/nvidia-smi.final.txt`.

Persistent service: `ac_prepare:review_service`, PID 118656 at report time. Attach: `tmux attach -t ac_prepare:review_service`. Log: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261113T155301Z-cd719d/logs/review_service.log`. Preparation/test processes completed with exit 0; the review service intentionally remains available across SSH disconnection. No download/eval/train sessions are active.

## Artifacts and limits

The required output files are present: environment and reconciliation reports, dataset eligibility report, download manifest, model comparison, empty predictions, null metrics, header-only per-group/error CSVs, training feasibility, research memo, and this report. See `OPERATIONS.md` for exact attach/status/finalization commands. Original snapshots, current/frozen comparisons, pre-review checkpoint, code before/after, pinned model revisions, dependencies and logs are preserved.

The copied Linux review runtime is independent of the Mac source and the transferred original database. The review API/form and all screenshot hashes passed verification; browser interaction remains untested. Inference packages, dedicated UI-TARS native prompt/coordinate handling and live model smoke tests remain unfinished and block evaluation. The 0–1000 parser's synthetic tests do not establish the native coordinate format of UI-TARS-1.5.

## Final validation addendum

The final real-service gate check identified mutable Label Studio `created_ago` display metadata in a Project 5 API annotation. This is not an annotation edit. The workflow now compares stable task fingerprints and content/reviewer/timestamp fields while preserving the original captured API bytes. Repeated preparation reuses the same session. Actual annotation timestamp/content changes still block reuse.

The final affected suite passed **44 tests** (superseding the earlier 43-test count above); the separate downloader suite passed **4 tests**. The initial failed check remains in `logs/sealing.log` for audit. Final gate verification and static artifact seal results are recorded in `evidence/completion_gate_verification.json`, `artifact_manifest.json`, and `sealing.exit` once the last sealing step completes.
