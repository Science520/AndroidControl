# Masked-input LoRA comparison

**Status: superseded.** This is the seed-1 report as written on 25 November. Seeds 2 and 3 have since completed; the three-seed results are in `final_multiseed_results.md`.

## Result

Step accuracy on 690 official-validation steps (137 episodes), final checkpoint, 95% episode-bootstrap interval:

| Input | Step accuracy | Action-type accuracy | Balanced accuracy | Macro-F1 | Median pointer error | Strict validity |
|---|---|---|---|---|---|---|
| A. Screenshot only | 32.0 (28.3–35.7) | 72.0 | 46.9 | 49.3 | 0.215 | 100.0 |
| B. Screenshot + goal + 3 previous actions | 62.6 (58.2–66.9) | 82.0 | 67.3 | 64.8 | 0.056 | 99.9 |
| C. Screenshot + step instruction | 85.1 (82.2–87.9) | 95.5 | 94.0 | 94.1 | 0.020 | 100.0 |

Paired differences on the same steps: B − A = +30.6 (25.9 to 35.6); C − A = +53.0 (49.2 to 56.8); C − B = +22.5 (17.9 to 26.9). The 600 held-out training steps give the same picture (32.3 / 62.5 / 84.2).

What this says:

- **A third of validation steps are solved with no instruction at all.** A model that never sees the goal or the instruction gets 32% of steps and 72% of action types right. This is the instruction-blind floor that I could not find reported for GUI navigation.
- **The fine-tuned VLM depends on the instruction far more than the frozen probes suggested.** The probe ladder on validation was 22.3 / 37.0 / 60.4; the VLM is 32.0 / 62.6 / 85.1. The gap between screenshot-only and full input is larger in the VLM (53 points) than in the probes (38).
- **Screenshot-only fails on exactly the actions that need intent.** It matches the other conditions on choosing "click" but gets 9% of typing steps (it knows to type, not what), 2% of open-app steps and 7% of back steps.

## Do the probe labels predict VLM behaviour?

Partly. On the 600 probe-labelled steps (120 per cell), the screenshot-only VLM scores:

| Probe cell | A. Screenshot only | B. Goal + history | C. Step instruction |
|---|---|---|---|
| Screen alone | 48.3 | 70.8 | 87.5 |
| Needs goal | 40.0 | 70.8 | 90.0 |
| Needs history given goal | 32.5 | 72.5 | 87.5 |
| Needs step instruction | 21.7 | 53.3 | 88.3 |
| Unresolved by probe | 19.2 | 45.0 | 67.5 |

- The screenshot-only VLM is 20.0 points (10.2 to 29.8) more accurate on "screen alone" steps than on the rest, so the label carries real signal.
- It is far from a clean partition: the VLM still gets 19–40% of the "not screen-sufficient" cells without any instruction, and misses half of the "screen alone" cell.
- "Unresolved by probe" steps are the hardest for every VLM condition (67.5 even with the step instruction), which fits the agreement-control finding: what the probe labels mostly measure is difficulty or label noise, not instruction dependence.
- The labels are moderately stable across three probe seeds: screen-only correctness agrees on 90% of 74,279 steps (kappa 0.73), the five-way cell on 68% (kappa 0.59), and all three seeds give the same cell for 56% of steps. Cell shares barely move (24% screen alone in each). Details in `audit/ladder_label_stability.json`.

## Matched conditions

Identical across A, B and C: model revision (Qwen2.5-VL-3B-Instruct, 66285546), LoRA (r 8, alpha 16, q_proj + v_proj), AdamW 2e-4 with weight decay 0.01, linear schedule, batch 1 × accumulation 4, gradient clip 1.0, seed 20261125, the 4,000 training steps and their order, 2,000 optimizer updates, 8,000 image exposures (one screenshot per example in every condition, at most 448 × 28 × 28 pixels), 154,300 supervised tokens, validation and probe-labelled sets, scoring. The final checkpoint is evaluated; nothing was selected on validation loss.

Not identical, by construction: input tokens seen (non-padding) were 4.78 M (A), 5.33 M (B) and 4.87 M (C), because the prompts differ in length.

| | A | B | C |
|---|---|---|---|
| Training loss, first 50 / last 50 updates | 0.806 / 0.488 | 0.570 / 0.324 | 0.674 / 0.278 |
| Validation loss, start / end | 1.331 / 0.539 | 0.982 / 0.382 | 1.389 / 0.304 |
| Training time (s) | 5,407 | 5,407 | 7,038 |
| Total run time (s) | 6,903 | 6,894 | 8,900 |
| Peak GPU memory, PyTorch / nvidia-smi (GiB) | 8.2 / 11.3 | 8.5 / 14.2 | 8.3 / 11.1 |
| Mean GPU utilisation (%) | 26 | 26 | 22 |

Validation loss was still falling slowly at 2,000 updates in all three, so none has converged; the comparison is at a matched budget, not at convergence.

## Per-action step accuracy (validation)

| Action (support) | A | B | C |
|---|---|---|---|
| click (420) | 34.8 | 56.4 | 83.6 |
| scroll (86) | 47.7 | 69.8 | 88.4 |
| wait (56) | 46.4 | 62.5 | 67.9 |
| type (53) | 9.4 | 81.1 | 98.1 |
| open_app (45) | 2.2 | 82.2 | 88.9 |
| back (29) | 6.9 | 69.0 | 100.0 |
| long_press (1) | 0.0 | 0.0 | 100.0 |

Episode-macro step accuracy: 27.0 / 62.2 / 85.6. Per-step predictions with episode ids are in each run's `predictions_validation.jsonl`; per-run metrics are in `lora/masked_input_summary.json`.

## Zero-shot baselines (same prompts, no training)

| Input | Step accuracy | Strict validity |
|---|---|---|
| Screenshot only | 1.0 | 8.3 |
| Goal + history | 11.7 | 32.8 |
| Step instruction | 14.8 | 16.4 |

The base model rarely emits the required action JSON, so these mostly measure format compliance and are not a useful floor. Every fine-tuned number above is learned from the 4,000 steps.

## Limits

- One seed so far; 4,000 training steps; 690 validation steps. Test data was not read.
- History is the previous three actions as text, not previous screenshots.
- Scoring is offline single-reference matching with a 0.14 pointer tolerance. It is not the benchmark's official action-matching score and the numbers are not comparable to published AndroidControl results.
- The step-instruction run was 30% slower than the other two for the same work, most likely CPU contention on that worker; it does not affect the matched quantities.

## Follow-up

Seeds 20261126 and 20261127 and the goal-only diagnostic completed on 25 November at 17:57 UTC. See `final_multiseed_results.md`.
