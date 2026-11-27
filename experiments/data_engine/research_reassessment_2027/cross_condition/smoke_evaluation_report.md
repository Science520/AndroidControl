# Smoke evaluation report

Lease `crosscond-smoke-20261126`, 26 November 2026, 07:50–08:02 UTC, four GPUs, nine jobs, all exited 0. **Every gate passed; the full run was started.** Raw outputs are in `smoke/predictions/`; the checks are in `smoke_check.json` (`check_smoke.py`).

## Sample

120 validation steps fixed by hash order within action type: click 39, scroll 20, type 15, open_app 15, back 15, wait 15, long_press 1 (`smoke_ids.json`). Every checkpoint regenerated its native cell on all 120. The three seed-1 checkpoints also ran each new text intervention on the first 40, which cover every action type.

## Gates

| Gate | Result |
|---|---|
| Checkpoint files match their manifests and load | 9 of 9 |
| Native outputs from the saved adapter identical to the stored training-time outputs | 1,080 of 1,080 raw strings; 0 scoring changes; 0 prompt-length differences |
| Saved prompt equals the specification | all 23 cells, every example |
| Prompt contains only allowed fields | all cells (see note) |
| Raw output, prompt, image grid and timing saved per example | yes |
| Files under `lora/` unchanged (adapter, config and prediction hashes before and after) | unchanged |
| ECHO holder restored and `verify_restoration.py` passes | yes |

Note on the field check: it flagged one example in one cell (C with the goal in the instruction slot). In that example the goal text begins with the same words as the step instruction, so the string test fires although only the goal was supplied. It is a false positive of the test, not a leak; the prompt builder cannot see the step instruction in that cell.

Consequence, by the rule fixed in the protocol: because native regeneration was exact for all nine checkpoints, the stored native predictions are reused and the full run generates only the missing cells.

## What the new cells produced (seed 1, 40 steps each)

These are pipeline checks on 40 examples, not results. They are listed so nothing is hidden; the full run on 690 steps and three seeds supersedes them.

| Checkpoint | Inference input | n | Step accuracy | Type accuracy | Strict validity | Seconds per generation |
|---|---|---|---|---|---|---|
| B (goal + history) | I0 | 40 | 17.5 | 37.5 | 100.0 | 0.85 |
| B | I0_Bm | 40 | 27.5 | 40.0 | 100.0 | 0.75 |
| B | I1 | 40 | 57.5 | 67.5 | 100.0 | 0.75 |
| B | I1_Bm | 40 | 45.0 | 55.0 | 100.0 | 0.79 |
| B | I3 (OOD) | 40 | 75.0 | 82.5 | 100.0 | 0.76 |
| B | IH_Bm | 40 | 32.5 | 50.0 | 100.0 | 0.75 |
| A (screenshot) | I1 (OOD) | 40 | 45.0 | 60.0 | 100.0 | 0.89 |
| A | I2 (OOD) | 40 | 40.0 | 60.0 | 87.5 | 0.97 |
| A | I3 (OOD) | 40 | 80.0 | 92.5 | 100.0 | 0.83 |
| C (step instruction) | I0 | 40 | 15.0 | 32.5 | 100.0 | 0.56 |
| C | I0_Cm | 40 | 17.5 | 27.5 | 100.0 | 0.48 |
| C | I1 | 40 | 45.0 | 52.5 | 100.0 | 0.70 |
| C | I1_Cs | 40 | 45.0 | 50.0 | 100.0 | 0.73 |
| C | I2 | 40 | 45.0 | 50.0 | 100.0 | 0.65 |

Invalid outputs: 5 of 40 in one cell only (A given goal + history). The model answered in prose, for example `Open the Foodro app.` or `Action: open_app{"app_name":"Vimeo"}`. They are kept and scored as wrong.

Peak GPU memory was 7.25 GiB per process. Generation took 0.5–1.4 seconds per example.

## What was not changed after the smoke test

No prompt, no scoring rule, no decoding setting. The only code change before the full run is the image-swap option, which was specified before the smoke outputs were read and does not alter the code path of the text interventions.
