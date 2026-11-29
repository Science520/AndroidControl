# Execution report: mix50 and lowlevel

28 November 2026. Six training runs and their evaluation are complete. Nothing is running. All four ECHO holder workers are computing (`GPU_restoration_final_report.md`).

## What ran

| Condition | Training input | Seeds | Status |
|---|---|---|---|
| mix50 | step instruction shown in half of the training examples, screenshot-only prompt in the other half | 20261125, 20261126, 20261127 | 3 of 3 complete |
| lowlevel | goal + previous actions + step instruction | same | 3 of 3 complete |

Everything else is as in the nine earlier runs: Qwen2.5-VL-3B at the pinned revision; LoRA r 8, alpha 16 on `q_proj` and `v_proj`; AdamW 2e-4, weight decay 0.01, linear schedule; batch 1 × accumulation 4; 2,000 updates; 8,000 image exposures; the same pixel limits; the same 4,000 training steps.

## Training runs

| Run | Native step accuracy | Training loss, first 50 → last 50 updates | Final validation loss | Training time | Total with in-run evaluation | Peak memory (process) | GPU |
|---|---|---|---|---|---|---|---|
| mix50, seed 1 | 84.3 | 0.769 → 0.388 | 0.320 | 2 h 15 min | 2 h 42 min | 8.2 GiB | 0 |
| mix50, seed 2 | 84.2 | 0.778 → 0.358 | 0.318 | 1 h 47 min | 2 h 25 min | 8.2 GiB | 1 |
| mix50, seed 3 | 84.6 | 0.806 → 0.369 | 0.316 | 2 h 20 min | 3 h 00 min | 8.2 GiB | 2 |
| lowlevel, seed 1 | 87.8 | 0.540 → 0.259 | 0.307 | 2 h 15 min | 2 h 42 min | 8.6 GiB | 3 |
| lowlevel, seed 2 | 88.3 | 0.571 → 0.224 | 0.311 | 1 h 42 min | 2 h 09 min | 8.6 GiB | 1 |
| lowlevel, seed 3 | 87.0 | 0.587 → 0.235 | 0.317 | 2 h 21 min | 3 h 00 min | 8.6 GiB | 0 |

Native accuracy is on the 690 validation steps, with the instruction shown for mix50 and the full input for lowlevel. mix50's training loss is higher because half of its examples have no instruction to predict from; its validation loss, measured with the instruction, is level with lowlevel's.

## Integrity checks (`dose_response/evals/ctx_20261128b/run_check.json`)

All six runs pass every check:

| Check | Result |
|---|---|
| 2,000 optimizer updates and 8,000 image exposures completed | 6 of 6 |
| Seed as specified | 6 of 6 |
| Configuration equal to the step-instruction run of the same seed on 18 fields (schedule, optimizer, LoRA, pixel limits, model revision, system prompt, exposure order, validation-loss ids) | 6 of 6, no differences |
| Exposure order re-derived from the seed equals the logged order | 6 of 6 |
| Training file hash equals the frozen manifest | 6 of 6 |
| Wrapper and training-script hashes equal the frozen plan | 6 of 6 |
| Final checkpoint at update 2,000, every file hash equal to its manifest | 6 of 6 |
| Test split not read; base weights not modified | 6 of 6 |

**Exact training prompts.** The training script does not record the prompt it builds, so I added a log to the wrapper before the runs (logging only) and re-ran the smoke test with it. For each run: 10,442 prompts logged; none differs from the prompt rebuilt on CPU from the data files; all 8,000 training exposures match, in order, a logged training prompt.

| Condition | Exposures with the instruction | Exposures without |
|---|---|---|
| mix50 (each seed) | 3,996 | 4,004 |
| lowlevel (each seed) | 8,000 (always goal + history + instruction) | 0 |

One point on comparability: the earlier seed-1 runs of A, B and C used the frozen seed-1 copy of the training script, and their seeds 2–3 the current one. All six new runs use the current one. The 18 configuration fields above are identical across both.

## Evaluation

39 cells, 26,910 generations, all complete; 28 outputs were invalid and count as wrong. Mean generation time 0.94 s.

| Check, per cell | Result |
|---|---|
| 690 rows in the validation order | 39 of 39 |
| Prediction file hash equals its record; adapter hash equals the checkpoint | 39 of 39 |
| Every saved prompt equals the specification rebuilt on CPU | 39 of 39 |
| Model-side process held no target; test split not read | 39 of 39 |
| No partial file | 39 of 39 |

Targets are joined to predictions only in `ctx_analyse.py`, on CPU.

Two cells were added to the frozen design before any run (amendment `ctx-v1.1` in `training_experiments_design.md`): goal only, and a wrong step instruction without goal and history, both for lowlevel.

## Nothing else changed

- The nine original checkpoints are byte-identical to the phase-0 audit.
- All earlier prediction files (cross-condition, wrong-instruction, format-shift) are unchanged: one combined hash taken before the lease and again after.
- Sealed test data, the sealed pilot, Label Studio Projects 1–13 and historical B1 results were not touched.
- No download of data or models. Ten arXiv pages were fetched over a direct connection with the proxy disabled.

## GPU use

| Lease | Time (UTC) | GPUs lent | GPU-hours lent | Jobs |
|---|---|---|---|---|
| Live validation of the new lease controller | 09:13–09:20 | 1 or 2 at a time | 0.07 | 5 short test leases |
| Smoke, first | 09:20–09:26 | 0 and 1 | 0.20 | 2 of 2 exit 0 |
| Smoke, with prompt log | 09:28–09:30 | 0 and 1 | 0.05 | 2 of 2 exit 0 |
| Main | 09:30–16:07 | up to 4 | 24.5 of a possible 26.5 | 18 of 18 exit 0 |

Total about 24.8 GPU-hours, against the estimate of 19–27 plus 1.2–1.7 for the two added cells. Mean GPU utilisation while lent was 22%: training and generation are limited by CPU, because other jobs on the shared 60-core quota use about 56 cores.

The two GPU-hours not lent in the main lease are the periods when a GPU had no ready job and was back with its holder worker (GPU 3 from 15:02, GPU 1 from 14:59 to 15:16 and from 16:03, GPU 2 from 15:37).

## Files

| What | Where |
|---|---|
| Checkpoints, logs, prompt logs, prompt verification | `dose_response/runs/{mix50,lowlevel}_seed*/` (read-only) |
| Predictions, per-cell records, checks, manifest | `dose_response/evals/ctx_20261128b/` (read-only) |
| Results | `ctx_results.json`, `cross_condition_results.md` |
| Lease records | `experiments/gui_factory/leases/ctx-smoke-20261128`, `ctx-smoke-20261128b`, `ctx-main-20261128` |
| Superseded, kept: first smoke outputs without prompt log; plans never used for a full run | `dose_response/runs/smoke_*.v1_no_prompt_log`, `dose_response/evals/ctx_20261128_PROPOSED`, `ctx_20261128a` |
