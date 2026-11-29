# Proposed training experiments: design and cost

28 November 2026. **Nothing in this file has been launched.** Code and data are prepared and checked on CPU (`stage3/dose_response/`). Per your directive, the design and cost are reported here before any new training run starts.

## What is proposed

Two new training conditions on AndroidControl, three seeds each, six runs.

| Condition | Training input | Why |
|---|---|---|
| **mix50** | step instruction shown in 50% of training examples; the other 50% get the screenshot-only prompt | exposure dose-response, first level (experiment B) |
| **lowlevel** | goal + previous actions + step instruction | the usual "low-level" setting; tests whether our step-instruction-only condition is unusual (experiment C) |

mix25 and mix75 are prepared (files built) and **not** proposed for launch. They would be run only if mix50 lands clearly between the 0% and 100% models, as the directive specifies.

## What is held fixed

Identical to the nine existing runs: Qwen2.5-VL-3B at the pinned revision; LoRA r 8, alpha 16, `q_proj` + `v_proj`; AdamW 2e-4, weight decay 0.01, linear schedule; batch 1 × accumulation 4; 2,000 updates; 8,000 image exposures; pixel limits; seeds 20261125, 20261126, 20261127; final checkpoint only; the unmodified training code (`lora/train_masked.py`, whose prompt function is swapped at run time by a wrapper).

**The same 4,000 training steps in the same order.** The new training files contain the identical step ids in the identical sequence (checked), so for a given seed the order of exposure is the same as for A, B and C. The existing 0% (A) and 100% (C) checkpoints are therefore the exact endpoints of the dose series.

## How the 50% is chosen

- Fixed by hash order within each action type, not by seed, so every seed uses the same split and seeds vary only initialisation and order, as before.
- Stratified: the instruction is shown for 50% of clicks, 50% of scrolls, 50% of waits and so on (1,998 of 4,000 examples; per-type shares between 0.496 and 0.500 for the six main actions).
- Nested: the 25% set is inside the 50% set, which is inside the 75% set.
- Examples without the instruction use the screenshot-only prompt (field deleted), not a `none` marker. Reason: it makes the 0% and 100% models exact endpoints. It also means a mix model has seen both layouts, which is the point of the manipulation and a limit on what it shows: exposure to the *no-field layout* and exposure to *acting without the instruction* cannot be told apart by this design alone.

Low-level prompt layout, fixed now: `Goal: <goal>`, `Previous actions:` …, `Instruction: <step>`, `Choose the next action.`

## Evaluation of the new checkpoints

690 validation steps, three seeds. Native accuracy comes from the end of each training run (with instruction for mix50; full input for lowlevel).

| Checkpoint | Cells |
|---|---|
| mix50 | no instruction, field deleted (a trained layout for this model); `Instruction: none`; goal; goal + history; wrong step instruction (mismatched pairing) |
| lowlevel | step instruction deleted (= goal + history layout); `Instruction: none`; goal and history deleted (= step-instruction layout); goal and history set to `none`; everything deleted; wrong step instruction with the true goal and history kept |

33 cells, 22,770 generations. The wrong-instruction cells reuse the frozen mismatched pairing and the evaluator-side scoring of the finished wrong-instruction run. The low-level wrong-instruction cell adds something the earlier run could not: the wrong instruction conflicts with a correct goal and history in the same prompt.

## Pre-registered outcomes

For each condition, per seed and seed-averaged, with paired episode-bootstrap intervals:

1. Native accuracy.
2. Accuracy with the instruction missing (field deleted; `none`).
3. Worst case over the canonical inputs.
4. Dependency gap: accuracy with no text minus the screenshot-only model's accuracy on the identical prompt (currently −15.0 for C, −1.1 for B).
5. Wrong-instruction behaviour: share that does what the wrong text says; share that answers "wait"; share that still produces the true action.
6. All of the above by action type.

Predictions that would count as support or refutation, fixed now:

| Question | Supports the hypothesis | Refutes it |
|---|---|---|
| Does exposure change dependency? (mix50 dependency gap) | between 0 and −15, or at 0 with native accuracy near C's (dependency removable at little cost) | at −15 or worse: exposure to instruction-free examples does not help |
| Does exposure change conflict handling? (mix50, wrong click instruction) | "wait" share clearly different from C's 73% | same as C |
| Is C an unusual condition? (lowlevel with step instruction deleted) | falls near or below B's native 62.2 with a "wait" default, as C does | keeps B-level accuracy: the dependency is specific to instruction-only training |

No monotonic dose-response will be claimed from three points (0, 50, 100). If mix50 is not between the endpoints, the dose-response study stops there.

## Cost, from measured figures

| Item | Basis | GPU-hours |
|---|---|---|
| 6 training runs, each with its end-of-run evaluation (1,290 generations) | measured 1.9–3.1 GPU-hours per run on this host | 12–18 |
| 22,770 evaluation generations | measured 1.07 (27 Nov) to 1.45 (28 Nov) GPU-seconds per generation including model loading | 6.8–9.2 |
| Smoke test of the two new conditions (2 updates each) | measured about 2 minutes per condition | 0.1 |
| **Total** | | **19–27** |

Holder downtime: about 6 to 8 hours in one lease on four GPUs (two waves of training, with the idle GPUs evaluating finished checkpoints during the second wave), after a 5-minute smoke lease. The upper ends were raised after this morning's format-shift run, which took 95 minutes against my estimate of 70. GPU utilisation will again be 20–35%: training and generation are limited by CPU under the shared quota, which showed throttling in about 10% of scheduler periods this morning.

If mix25 and mix75 are later approved: 6 more runs, about 19–27 GPU-hours more.

## Risks

- **Two things change together in mix50** (stated above). A cleaner but costlier follow-up would mix `Instruction: none` examples instead of field-deleted ones. The format-shift result (`format_shift_results.md`) makes the layout reading less likely, since C loses nothing when its field is renamed or moved, but it does not remove it.
- **Holder restart.** After this morning's 95-minute lease the controller's own check timed out before the holder had warmed up; the watchdog completed the verification (`GPU_restoration_report.md`). The same can happen after a longer lease.
- **Budget.** 2,000 updates is the same budget as before; the mix model sees each layout half as often as A or C does. A difference from C could partly be less practice with instructions. Native accuracy tells how large that cost is.
- **Three seeds** detect differences of a few points in the dependency gap (seed SD so far 0.3–2.7), not smaller ones.
- **Prior work.** The Information Abundance Paradox already reports a dose-response of this kind for text question answering. This experiment transfers the design to an agent; it is not a new design.

## To launch (after your approval)

1. Smoke lease: `dose_response/evals/ctx_20261128_PROPOSED/smoke_spec.json` (2 updates each of mix50 and lowlevel).
2. Main lease: `dose_response/evals/ctx_20261128_PROPOSED/spec.json` (6 training runs, 12 evaluation jobs; the smoke jobs are no longer in it).
3. Holder verified after each lease, as always.

## Amendment ctx-v1.1 (28 November, 09:25 UTC, before any training or evaluation run)

Made after the execution directive of 28 November and before any model existed. Training is unchanged.

1. **Two evaluation cells added for lowlevel**, because the directive lists them and the second is its main new test:
   - goal only (history and step instruction deleted);
   - wrong step instruction with goal and history deleted. Together with the prepared "wrong step instruction with the true goal and history kept" cell, this gives a within-model contrast: does a correct goal and history reduce how often the wrong instruction is followed?
   The evaluation is now 39 cells and 26,910 generations (was 33 and 22,770), about 1.2–1.7 GPU-hours more.
2. **GPU leasing changed** from the whole-service v3/v4 lease to the v5 selective per-GPU lease (`experiments/gui_factory/resource_manager/v5_selective/`). Jobs are no longer pinned to GPUs; evaluation jobs start when their training job has exited successfully. A GPU with no ready job goes back to its ECHO holder worker at once.
3. Plan and specifications rebuilt as `dose_response/evals/ctx_20261128a/` with new frozen hashes. The earlier `ctx_20261128_PROPOSED/` is kept and was never run. The pre-amendment code is kept as `ctx_common.v1_before_amendment.py` and `ctx_eval.v1_before_amendment.py`.
4. All 10,350 evaluation prompts (15 cell types × 690 steps, native cells included) were rebuilt on CPU and checked: 0 violations (`dose_response/check_ctx_prompts.json`).
