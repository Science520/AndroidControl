# Format-shift control: protocol

Version `fs-v1`, frozen 28 November 2026 before any inference. Run directory: `stage3/format_shift/runs/fs_20261128a/`. Nine existing AndroidControl checkpoints, no training, 690 validation steps, test data not read.

## Question

When a fine-tuned checkpoint is given an input other than its training input, how much of the loss comes from the information being absent and how much from the prompt looking unfamiliar? Earlier cells changed both at once. Here the information is held exactly constant and only the form changes.

## Cells

Every cell gives the checkpoint all the text its native prompt gives, verbatim, and nothing else. System prompt, image, pixel limits, decoding, weights, data and scorer are unchanged.

| Checkpoint | Cell | User text | What changes |
|---|---|---|---|
| C (trained on `Instruction: <step>`) | native (exists) | `Instruction: <step>` / `Choose the next action.` | – |
| C | `C_rename` | `Task: <step>` / `Choose the next action.` | field label |
| C | `C_reorder` | `Choose the next action.` / `Instruction: <step>` | order |
| C | `C_altfield` | `Goal: <step>` / `Choose the next action.` | same text in another context field |
| B (trained on `Goal` + `Previous actions`) | native (exists) | `Goal: <goal>` / `Previous actions:` … | – |
| B | `B_rename` | `Task: <goal>` / `Action history:` … | both field labels |
| B | `B_reorder` | `Previous actions:` … / `Goal: <goal>` | order of the two fields |
| B | `B_altfield` | `Instruction: <goal>` / `Previous actions:` … | goal text in another context field |

Already measured and reused as the comparison: information removed with the native layout kept (C: `Instruction: none`; B: `Goal: none` + `Previous actions: none`, and history alone set to `none`), and the field deleted.

Model A has no text field, so it has no format-shift cell.

6 cell types × 3 seeds × 690 steps = 12,420 generations, about 3.7 GPU-hours and 70 minutes of holder downtime at the measured rate (slightly above the 3 GPU-hour target, because each of the three manipulations is run for both models).

CPU check before freezing: all 4,140 prompts contain every piece of native text verbatim, differ from the native prompt, and contain no target. (Ten prompts tripped a string test because the goal begins with the same words as the step instruction; only the goal was supplied.)

## Pre-registered contrasts

All paired on the same steps within a checkpoint, seed-averaged, 95% episode bootstrap, per-seed values reported.

1. **Format-shift cost:** native minus each of rename, reorder, alt-field, for B and for C.
2. **Missing-information cost at the native layout:** native minus the `none` version (already measured: C 74.2, B 35.5, B history only 24.7).
3. **Ratio:** largest format-shift cost divided by the missing-information cost, per model.
4. Per action type; originally-correct and originally-wrong subsets; invalid outputs counted as wrong.

## Decision rules, fixed now

- **"Format shift is negligible for this model"** if the upper end of the 95% interval of the loss is below 5 points for all three manipulations.
- **"Missing information and format shift are separable"** if the largest format-shift loss is below a quarter of the missing-information loss for that model.
- **Bearing on the dependency claim.** With no text, C is 15.0 points below the screenshot-only model. If any pure format change costs C 10 points or more, a layout-fragility explanation of that deficit cannot be set aside. If all cost under 5, layout fragility of this kind does not account for it. Caveat stated in advance: "no field at all" is a larger change than renaming or reordering, so this control bounds the format explanation; it cannot exclude it.

## What this control cannot show

- It varies three kinds of form change, chosen by me. Others (paraphrased closing sentence, different separators) are untested.
- It says nothing about format changes that also remove information; those are the earlier cells.

## Smoke test and gates

Seeds 1 and 2 of B and C run their three cells on the first 40 ids of the existing smoke sample (480 generations). Gates: checkpoint and frozen-file hashes; every saved prompt equals the specification rebuilt on CPU and passes the same-information check; outputs saved and parsed; nothing under `lora/` or earlier prediction directories changes; ECHO holder restored and verified.

## Frozen hashes (sha256, first 16)

| File | Hash |
|---|---|
| `fs_interventions.py` | `37a54ba77db0a077` |
| `fs_eval.py` | `ec0e18da25267716` |
| `cross_condition/interventions.py` (unchanged) | `a2cce362cc1cd0da` |

## Addendum: smoke result and freeze (28 November, 06:46 UTC)

Lease `formatshift-smoke-20261128`, 06:40:23–06:44:53 UTC, four jobs, all exit 0. All gates passed (`runs/fs_20261128a_smoke/run_check.json`): 12 of 12 cells, 480 generations, every prompt equal to the specification and passing the same-information check, 0 invalid outputs, frozen files unchanged, nothing under `lora/` or the earlier prediction directories changed, ECHO holder restored and `verify_restoration.py` passes. Nothing was changed after the smoke test. The full run uses `runs/fs_20261128a/plan.json`.
