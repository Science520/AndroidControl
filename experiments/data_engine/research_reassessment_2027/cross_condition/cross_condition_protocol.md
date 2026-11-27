# Cross-condition evaluation protocol

Written 26 November 2026, before any cross-condition inference was run. Prompt definitions are frozen in `interventions.py` (sha256 `a2cce362cc1cd0dad8ce824fdfdd1b48d7d5acd8132edfd24f797388cab91cc7`). They were written from the training code, not from any validation outcome, and are not changed after the smoke test.

## Question

What does each fine-tuned checkpoint rely on at inference time, and can one source of task information stand in for another? Nine existing checkpoints (three training conditions × three seeds) are evaluated under inputs they were and were not trained on. No training.

## Models

| | Training input | Checkpoints |
|---|---|---|
| A | screenshot only | `lora/runs/screen_seed{20261125,20261126,20261127}/checkpoint-02000` |
| B | screenshot + goal + up to 3 previous actions (text) | `lora/runs/goal_history_seed…/checkpoint-02000` |
| C | screenshot + step instruction | `lora/runs/step_seed…/checkpoint-02000` |

## Inference conditions

Only the text of the user turn changes. System prompt, image, pixel limits, message structure, decoding (greedy, 96 new tokens, batch 1) and scoring are those of training-time evaluation.

Canonical formats (identical to a training prompt; as an ablation this is "field removed"):

| ID | User text |
|---|---|
| I0 | `Choose the next action.` |
| I1 | `Goal: <goal>` + newline + `Choose the next action.` |
| I2 | `Goal: <goal>`, `Previous actions:`, numbered actions or `none`, `Choose the next action.` |
| I3 | `Instruction: <step instruction>` + newline + `Choose the next action.` |

Explicit missing-information marker, inside the checkpoint's own trained template:

| ID | For | User text |
|---|---|---|
| I0_Bm | B | `Goal: none`, `Previous actions:`, `none`, … |
| I1_Bm | B | `Goal: <goal>`, `Previous actions:`, `none`, … |
| IH_Bm | B | `Goal: none`, `Previous actions:`, numbered actions, … |
| I0_Cm | C | `Instruction: none`, … |
| I1_Cs | C | `Instruction: <goal>`, … (goal placed in the instruction slot) |

`none` is the marker B's template already uses for an empty history (764 of 4,000 training steps), so I1_Bm is in-distribution in form for B. `Goal: none` and `Instruction: none` were never seen in training.

All text comes from the source data: the episode goal, the step instruction, and the targets of the up-to-three steps immediately before the current one. Nothing is invented and no future or current action is supplied.

## Matrix

| Model | I0 | I1 | I2 | I3 | Marker / slot variants |
|---|---|---|---|---|---|
| A | native (reused) | OOD | OOD | OOD | – |
| B | ablation (field removed) | ablation (field removed) | native (reused) | OOD | I0_Bm, I1_Bm, IH_Bm |
| C | ablation (field removed) | substitution | substitution | native (reused) | I0_Cm, I1_Cs |

14 new cells per seed, 42 in all, on the 690 validation steps. Four of them per seed (B: I0_Bm, I1_Bm; C: I0_Cm, I2) are also run on the 600 probe-labelled held-out training steps, for the probe comparison.

## Pre-registered choices

- **Primary outcome:** paired change in step accuracy, within a checkpoint, when its native information is removed.
- **Primary missing-information intervention:** the explicit marker in the checkpoint's own template (B: I0_Bm for everything, I1_Bm for history only; C: I0_Cm). Reason: it changes the content and keeps the message structure the checkpoint was trained on. The field-removed versions (I0, I1) are the robustness check, and are also the cells used for cross-model comparison because every model then sees the same text.
- **Secondary outcome (substitution):** C under I2 and I1, compared with C under I0_Cm (floor) and I3 (ceiling). Recovery fraction = (substitute − floor) / (native − floor). I1_Cs is a robustness check on format.
- **OOD cells** (A under I1–I3, B under I3) are reported separately and never ranked against native cells.
- **Exploratory, labelled as such:** IH_Bm (history without goal), and any breakdown by app or episode position.
- **Statistics:** per-step scores are averaged over the three seeds, then episodes are resampled (4,000 bootstrap draws) for 95% intervals; differences are paired on the same steps. Seeds are never counted as extra episodes. Per-seed values and their standard deviation are reported alongside. Action classes with fewer than 30 validation steps (back 29, long_press 1) are shown but not interpreted.
- **Invalid outputs** count as wrong and are reported per cell; none are dropped.
- **Scoring** is unchanged: strict JSON, pointer tolerance 0.14, exact match for scroll direction, case-insensitive match for typed text and app name.

## Reuse of existing predictions

Native cells (A/I0, B/I2, C/I3) already have predictions from the end of each training run, generated from the in-memory model. The new cells load the saved adapter. Rule, fixed before the smoke test: the smoke test regenerates every native cell on 120 validation steps from the saved adapter. If all raw outputs are identical to the stored ones for all nine checkpoints, the stored native predictions are reused. If any differ, native cells are regenerated in the full run with the new pipeline and the stored ones are kept only as a cross-check.

## Smoke test and gates

Sample: 120 validation steps, fixed by hash order within action type (click 39, scroll 20, type 15, open_app 15, back 15, wait 15, long_press 1): `smoke_ids.json`. Every checkpoint regenerates its native cell on all 120; the three seed-1 checkpoints also run each of their new cells on the first 40.

Gates for the full run:

1. Every checkpoint's files match its manifest and it loads.
2. Native regeneration meets the reuse rule above, or the plan switches to regeneration.
3. Every cell's user text contains only its allowed fields (enforced in code; checked again on the saved prompts).
4. Raw outputs, prompts and timings are saved for every example.
5. No file under `lora/` changes (hashes compared before and after).
6. The ECHO holder is restored and verified after the smoke lease.

Low validity or low accuracy in a new cell is a result, not a gate failure. Prompts are not edited in response to smoke outcomes.

## Execution

Resource Manager v3 lease with the v4 multi-GPU adapter, one process per checkpoint and priority tier, one GPU each, in tmux. Order: within-model ablations and substitution on validation first, then the probe-labelled cells, then OOD and exploratory cells. Outputs go to `cross_condition/predictions/<checkpoint>/<inference id>/<eval set>.jsonl` with a `.meta.json` beside each. Code: `cross_eval.py` (sha256 `024fbf88124dbace2c4b1a4f99512378cc1866ece62d2e37150f916c0d04628b` at the time of writing).

Test data is not read. Nothing is trained.

## Addendum 1 (26 November, 07:53 UTC; written while the smoke test was running, before any of its outputs were read)

One exploratory control is added to the end of the queue, because question 4 (does screenshot-only training learn a visual policy or action priors?) cannot be answered by changing text alone:

- **Image-swap control, `<native id>_swap`:** each checkpoint is run with its native text and the screenshot of a different validation episode (fixed pairing by hash order; the donor step is recorded). The target is unchanged. Whatever accuracy remains is what the model gets without seeing the right screen: action priors for A, text-only performance for B and C.
- Three seeds, validation only, lowest priority tier. It is exploratory and is reported separately from the matrix.
- It is the only cell type in which the image differs from the original; image preprocessing is unchanged.

## Addendum 2: freeze for the full run (26 November, 08:04 UTC)

Smoke outcome against the gates: all nine checkpoints loaded with matching hashes; native regeneration reproduced the stored raw outputs on 1,080 of 1,080 examples; every saved prompt equals its specification and contains only its allowed fields; nothing under `lora/` changed; the ECHO holder was restored and verified. Details in `smoke_evaluation_report.md`.

Decisions that follow from the pre-registered rules:

- Stored native predictions are **reused** (A/I0, B/I2, C/I3 on both evaluation sets). The full run generates only the 63 missing cells: 42 text-intervention cells on validation, 12 on the probe-labelled set, 9 image-swap cells.
- No prompt was changed after the smoke test. `interventions.py` is still `a2cce362cc1cd0da…`.
- `cross_eval.py` gained the image-swap option described in Addendum 1 (diff against `cross_eval.smoke_version.py`: the image path and three bookkeeping fields). Text-intervention cells run the same code path as in the smoke test. Hash for the full run: `66aa358aa58195d2…`; donor pairing in `image_swap.py` (`3838c3123ea6c72d…`), checked on CPU: 690 donors, none from the same episode, none with the same screenshot.
- Plan: `plan_full.json` (`46984e890d1c405f…`), 30 jobs in four priority tiers over four GPUs.
