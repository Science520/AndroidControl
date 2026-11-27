# Masked-input LoRA: three-seed results

Written 26 November 2026. All nine training runs for the three main conditions completed (three seeds each); none is partial, failed or missing. The goal-only diagnostic has two seeds and is reported separately at the end. Machine-readable version: `masked_input_summary.json`; per-job audit: `job_completion_audit.json`.

## Main result

Step accuracy on 690 official-validation steps (137 episodes), final checkpoint of each run:

| Input | Seed 1 | Seed 2 | Seed 3 | Mean | SD across seeds | 95% interval over episodes |
|---|---|---|---|---|---|---|
| A. Screenshot only | 32.0 | 31.3 | 31.7 | 31.7 | 0.4 | 28.1–35.2 |
| B. Screenshot + goal + 3 previous actions | 62.6 | 62.3 | 61.6 | 62.2 | 0.5 | 58.2–66.2 |
| C. Screenshot + step instruction | 85.1 | 85.9 | 85.2 | 85.4 | 0.4 | 82.4–88.2 |

The interval is an episode bootstrap of the per-step score averaged over the three seeds. Seeds are not treated as extra evaluation episodes.

Paired differences on the same steps (seed-averaged, episode bootstrap), with the per-seed differences:

| Contrast | Step accuracy difference | 95% interval | Per seed |
|---|---|---|---|
| B − A | +30.5 | 26.1 to 35.1 | 30.6, 31.0, 29.9 |
| C − A | +53.7 | 50.2 to 57.5 | 53.0, 54.6, 53.5 |
| C − B | +23.2 | 19.5 to 26.9 | 22.5, 23.6, 23.6 |

The 600 held-out training steps agree: 33.2 / 62.5 / 83.8, with differences +29.2, +50.6 and +21.3.

Two sources of uncertainty, and they are very different in size:

- **Training seed:** standard deviation of 0.4–0.5 points on step accuracy. The seed changes LoRA initialisation and data order.
- **Evaluation sample:** intervals of about ±3.5–4 points, because there are only 137 validation episodes. This is the uncertainty that matters, and more seeds would not reduce it.

## Other metrics (validation, mean ± SD across three seeds)

| Metric | A | B | C |
|---|---|---|---|
| Action-type accuracy | 70.6 ± 1.3 | 80.7 ± 1.6 | 95.7 ± 0.2 |
| Balanced accuracy | 47.2 ± 0.6 | 66.9 ± 0.9 | 94.6 ± 0.6 |
| Macro-F1 | 48.7 ± 0.9 | 63.9 ± 1.2 | 94.6 ± 0.5 |
| Episode-macro step accuracy | 26.9 ± 0.4 | 61.9 ± 0.8 | 85.4 ± 0.7 |
| Median pointer error (normalised) | 0.215 ± 0.010 | 0.051 ± 0.004 | 0.020 ± 0.001 |
| Strict output validity | 100.0 | 99.97 | 100.0 |
| Final validation loss | 0.544 ± 0.005 | 0.381 ± 0.001 | 0.306 ± 0.003 |

On the probe-labelled set, balanced accuracy for condition C varies more (85.5, 93.5, 85.9). That set has very few examples of the rare actions, so one prediction moves it by several points; it is not a seed effect worth interpreting.

## Per-action step accuracy (validation, mean of three seeds; per-seed values in the JSON)

| Action (support) | A | B | C |
|---|---|---|---|
| click (420) | 33.1 | 55.6 | 83.7 |
| scroll (86) | 52.3 | 70.5 | 87.6 |
| wait (56) | 47.6 | 66.1 | 72.0 |
| type (53) | 9.4 | 81.8 | 97.5 |
| open_app (45) | 3.0 | 80.7 | 89.6 |
| back (29) | 5.7 | 62.1 | 100.0 |
| long_press (1) | 0.0 | 0.0 | 100.0 |

Screenshot-only recognises that a step is a typing step 88% of the time but gets the text right 9% of the time; it almost never predicts "back" or the right app to open. Classes with fewer than 60 examples move by several points between seeds (for example "back" under B: 69.0, 58.6, 58.6).

## Learning curves

Validation loss, mean of three seeds, every 250 updates:

| Updates | 0 | 250 | 500 | 750 | 1000 | 1250 | 1500 | 1750 | 2000 |
|---|---|---|---|---|---|---|---|---|---|
| A | 1.331 | 0.669 | 0.616 | 0.583 | 0.565 | 0.554 | 0.554 | 0.545 | 0.544 |
| B | 0.982 | 0.519 | 0.467 | 0.433 | 0.415 | 0.394 | 0.392 | 0.385 | 0.381 |
| C | 1.389 | 0.429 | 0.364 | 0.337 | 0.333 | 0.320 | 0.315 | 0.309 | 0.306 |

Loss fell by about 0.01 over the last 500 updates in every condition. **The runs have not converged**; this is a comparison at a matched budget of 2,000 updates on 4,000 steps, and the gaps could change with more training or more data. No checkpoint was chosen by validation loss.

## Agreement with the probe categories

Step accuracy on the 600 probe-labelled steps (120 per category, mean of three seeds):

| Probe category | A | B | C |
|---|---|---|---|
| Screen alone | 48.1 | 70.3 | 86.1 |
| Needs goal | 41.9 | 72.2 | 88.6 |
| Needs history given goal | 31.9 | 74.7 | 89.4 |
| Needs step instruction | 25.0 | 52.5 | 87.5 |
| Unresolved by probe | 19.2 | 42.5 | 67.2 |

The screenshot-only model is 18.5 points (9.3 to 27.9) more accurate on "screen alone" steps than on the rest (per seed 20.0, 19.0, 16.7). The categories order the VLM's behaviour correctly but do not partition it: the instruction-blind model still solves 19–42% of steps the probe said needed more input.

## Matched quantities

Identical in every run: model revision, LoRA configuration, optimizer, schedule, 4,000 training steps, 2,000 updates, 8,000 image exposures, 154,300 supervised tokens, evaluation sets and scoring. Within a seed, the three conditions share the same data order (schedule hashes match).

Different by construction: non-padding input tokens were 4.78 M (A), 5.33 M (B) and 4.87 M (C), because the prompts differ in length.

## Goal-only diagnostic (separate; two seeds; not part of the planned comparison)

I added screenshot + goal without history to keep the fourth GPU busy and to split the B − A gain.

| | Seed 1 | Seed 2 | Mean | 95% interval over episodes |
|---|---|---|---|---|
| Step accuracy, validation | 57.4 | 55.9 | 56.7 | 52.5–61.0 |

| Contrast (two seeds) | Difference | 95% interval |
|---|---|---|
| Goal − screenshot only | +25.0 | 21.2 to 28.9 |
| Goal + history − goal | +5.8 | 3.0 to 8.6 |

Most of the 30-point gain from B comes from the goal; three previous actions as text add about 6 points. History helps most where the next action depends on what was just done: "back" 41 → 62, "open_app" 50 → 81, "wait" 55 → 66.

Caveats specific to this condition: two seeds, not three; it was run with a later version of the training script (one added prompt branch; the seed-1 script is kept as `lora/train_masked.seed1_frozen.py`); and it was not in the original design, so treat it as exploratory.

## Per-job audit, lease `masked-input-seeds23-20261125` (validation metrics)

Seed-1 runs are in `masked_input_lora_report.md` and `masked_input_summary.json`. All eight experiment jobs exited 0 with 2,000 updates, 8,000 exposures, a final checkpoint, 690 + 600 predictions and a result manifest. None timed out, none is partial.

| Job | Status | GPU | Non-padding tokens | Train loss (last 50) | Val loss | Step acc | Type acc | Bal acc | Macro-F1 | Validity | Median pointer error | Runtime (s) | Peak GPU MiB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `screen_seed20261126` | completed | 0 | 4,784,116 | 0.467 | 0.545 | 31.3 | 69.7 | 46.8 | 47.7 | 100.0 | 0.206 | 7,033 | 10,529 |
| `screen_seed20261127` | completed | 0 | 4,784,116 | 0.451 | 0.548 | 31.7 | 70.0 | 47.9 | 49.0 | 100.0 | 0.225 | 9,680 | 11,223 |
| `goal_history_seed20261126` | completed | 1 | 5,330,648 | 0.280 | 0.381 | 62.3 | 81.2 | 67.5 | 64.3 | 100.0 | 0.049 | 7,028 | 15,335 |
| `goal_history_seed20261127` | completed | 1 | 5,330,648 | 0.293 | 0.381 | 61.6 | 79.0 | 65.9 | 62.6 | 100.0 | 0.048 | 10,034 | 14,525 |
| `step_seed20261126` | completed | 2 | 4,869,698 | 0.237 | 0.310 | 85.9 | 95.9 | 95.2 | 95.0 | 100.0 | 0.020 | 7,031 | 11,725 |
| `step_seed20261127` | completed | 2 | 4,869,698 | 0.243 | 0.303 | 85.2 | 95.8 | 94.5 | 94.6 | 100.0 | 0.021 | 10,110 | 11,717 |
| `goal_seed20261125` | completed | 3 | 5,008,498 | 0.351 | 0.394 | 57.4 | 78.8 | 59.4 | 59.3 | 99.9 | 0.057 | 9,412 | 15,037 |
| `goal_seed20261126` | completed | 3 | 5,008,498 | 0.298 | 0.388 | 55.9 | 76.1 | 56.4 | 56.2 | 100.0 | 0.056 | 11,151 | 15,073 |

A ninth job, `smoke_goal`, was a two-update smoke test of the added condition and is not an experiment.

## What was measured, and what was not

Measured: the three-condition comparison above, three seeds each, on validation and on 600 held-out training steps.

Not measured:

- Convergence, or the same comparison at larger data or longer training.
- Test-set performance. Test data was never read.
- The official AndroidControl metric. Scoring here is offline single-reference matching with a 0.14 pointer tolerance, so these numbers are not comparable to published results.
- History with previous screenshots. History here is previous actions as text only.
- Any model other than Qwen2.5-VL-3B, any dataset other than AndroidControl, and any image resolution above the 448 × 28 × 28 pixel cap.
- Evaluation of a model under inputs it was not trained on (for example the step-instruction model tested without the instruction).
- Any data-selection effect on a VLM. The selection result (agreement-only ≥ decisive) is still at frozen-probe level only.
