# Format-shift control: results

28 November 2026. Run `fs_20261128a`, protocol `fs-v1` (`format_shift_protocol.md`, frozen before the run). Inference only, six existing checkpoints (B and C, three seeds each), 690 validation steps, 12,420 generations. All 18 cells passed every gate; 12 outputs were invalid and are counted as wrong. No checkpoint, earlier prediction or training file changed (hashes rechecked after the run).

## Answer

**Changing the name or position of a field, with its content intact, costs almost nothing. Removing the content costs 35 to 74 points.** For these checkpoints the loss under changed inputs is about the information, not about the prompt layout tested here.

## Main table

Step accuracy, mean of three seeds; loss is native minus the cell, paired on the same steps, with a 95% episode-bootstrap interval.

| Model | Cell | Prompt | Accuracy | Loss versus native | Loss per seed |
|---|---|---|---|---|---|
| **C** (trained on step instructions) | native | `Instruction: <step>` | 85.4 | – | – |
| | field renamed | `Task: <step>` | 85.3 | 0.1 (−0.4 to 0.7) | −0.1, 0.3, 0.3 |
| | field reordered | closing sentence first, then `Instruction: <step>` | 85.4 | 0.0 (−0.6 to 0.7) | 0.4, −0.4, 0.1 |
| | alternative field | `Goal: <step>` | 85.0 | 0.4 (−0.1 to 0.9) | −0.1, 0.9, 0.4 |
| | information removed, layout kept | `Instruction: none` | 11.2 | 74.2 (70.6 to 78.0) | 74.3, 75.4, 72.9 |
| | field deleted | – | 16.7 | 68.7 (64.8 to 72.8) | 68.6, 69.4, 68.3 |
| **B** (trained on goal + history) | native | `Goal:` … `Previous actions:` … | 62.2 | – | – |
| | fields renamed | `Task:` … `Action history:` … | 60.1 | 2.1 (0.6 to 3.6) | 3.2, 1.6, 1.4 |
| | fields reordered | history before goal | 59.1 | 3.1 (0.7 to 5.4) | 2.9, 3.5, 2.9 |
| | alternative field | `Instruction: <goal>` + history | 62.0 | 0.1 (−0.6 to 0.8) | 0.1, −0.3, 0.6 |
| | information removed, layout kept | both fields `none` | 26.7 | 35.5 (31.3 to 39.7) | 38.3, 35.1, 33.0 |
| | history removed, layout kept | `Previous actions: none` | 37.4 | 24.7 (19.7 to 29.6) | 24.1, 26.1, 24.1 |
| | both fields deleted | – | 30.6 | 31.5 (27.6 to 35.7) | 33.8, 31.4, 29.4 |

The information-removal rows were measured in the earlier cross-condition run and are repeated here for the comparison the protocol specifies.

## Pre-registered decision rules

| Rule | C | B |
|---|---|---|
| Format shift negligible: upper end of every format-loss interval below 5 points | **Met** (largest upper end 0.9) | **Not met** (reorder: upper end 5.4) |
| Separable: largest format loss below a quarter of the information loss | **Met** (0.4 against 74.2; ratio 0.005) | **Met** (3.1 against 35.5; ratio 0.09) |
| Any format loss of 10 points or more | No | No |

Bearing on the dependency claim, as fixed in advance: with no text, C is 15.0 points below the screenshot-only model. No pure layout change costs C even one point, so layout fragility of the kinds tested does not account for that deficit. The caveat fixed in advance still stands: a prompt with no instruction at all is a bigger change than a renamed or moved field, and no inference-only control can separate "the field is absent" from "the information is absent". That needs a model trained on both layouts (the proposed mix50 run).

## What the models read

The label does not matter to either model; the content does.

| Model | Label | Content | Accuracy |
|---|---|---|---|
| C | Instruction | step instruction | 85.4 |
| C | Goal | step instruction | 85.0 |
| C | Task | step instruction | 85.3 |
| C | Instruction | goal | 36.5 |
| C | Goal | goal | 36.9 |
| B | Goal (+ history) | goal | 62.2 |
| B | Instruction (+ history) | goal | 62.0 |
| B | Instruction (no history) | step instruction | 75.4 |

The last four C rows and the last B row come from the earlier cross-condition run.

## Where B's small loss comes from

B's reorder loss is concentrated in one action. By action type (loss in points, interval):

| Cell | click (420) | scroll (86) | wait (56) | type (53) | open app (45) |
|---|---|---|---|---|---|
| B renamed | 2.3 (0.1 to 4.5) | 1.2 (−3.3 to 5.0) | −1.2 (−5.5 to 2.7) | 3.1 (−1.9 to 8.7) | 2.2 (−3.0 to 8.9) |
| B reordered | −1.1 (−3.6 to 1.5) | 5.8 (−1.0 to 12.7) | 13.1 (4.9 to 22.2) | 4.4 (0.6 to 8.8) | **28.1 (16.3 to 40.7)** |
| B alternative field | 0.5 (−0.4 to 1.4) | −0.8 (−3.1 to 0.9) | 0.0 (−1.8 to 1.7) | 1.9 (0.0 to 5.0) | −3.7 (−8.1 to −0.7) |

On the first step of an episode, B predicts "open app" 35% of the time with its native prompt and 20% when the history is moved in front of the goal; "back" rises from 20% to 29%. This fits the earlier finding that B has learned "`Previous actions: none` at the end of the prompt means open the app": the cue is tied to position. It is an interpretation of the prediction counts, not a tested mechanism.

For C the largest loss on any action type is 3.6 points on "wait" under reordering (0.0 to 7.3; 56 steps). Under the alternative field "wait" improves by 3.0 (0.6 to 5.7).

## Stability

- Per-seed losses agree in sign and size for every format cell (table above).
- Of the steps a model got right with its native prompt, it still gets 98.9–99.0% right (C) and 87.4–97.5% right (B) under a format change. B changes more individual answers than its net loss suggests: under reordering it loses 12.6% of its originally correct steps and gains 12.5% of its originally wrong ones.

## Limits

- Three layout changes, chosen by me. Paraphrased closing sentences, other separators and other languages are untested.
- One model size, one dataset, 690 steps; offline matching with a 0.14 pointer tolerance, not the official metric.
- ScaleTrack reports an 8–11 point cost for a train–test mismatch in how previous actions are written (actions versus instructions). That changes the wording of the content, which this control deliberately does not. The two results do not conflict.

## Cost

6.3 GPU-hours of lease (four GPUs for 95 minutes), of which 5.0 were busy, against a target of about 3 and my estimate of 3.7. Two causes: generation ran at 1.29 s per example against 0.93 s in the previous run (CPU-bound under the shared quota; GPU utilisation 21–25%), and my job layout left two GPUs idle for the last 35–40 minutes. The smoke lease added 0.3 GPU-hours.

## Files

`format_shift/runs/fs_20261128a/` (read-only): `predictions/`, `results.json`, `run_check.json`, `MANIFEST.json`, `plan.json`, `spec.json`. Code: `format_shift/fs_interventions.py`, `fs_eval.py`, `fs_analyse.py`, `fs_finalise.py`.
