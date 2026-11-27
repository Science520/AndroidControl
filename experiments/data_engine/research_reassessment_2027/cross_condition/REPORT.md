# Cross-condition evaluation of existing GUI-agent checkpoints: final report

26 November 2026. Nothing is running. The ECHO holder is restored and verified on all four GPUs. No model was trained, no test data was read, Label Studio was not touched.

## Recommendation on H5

**H5 is not strong enough to anchor the paper.** The frozen-feature probe predicts which steps a fine-tuned model gets right only modestly (r about 0.3, AUC 0.62–0.70), and it barely predicts sensitivity to removing an input, which is what H5 is about (r 0.03–0.31). Two of its four specific predictions fail: steps the probe calls "screen-sufficient" lose exactly as much as other steps when the instruction is removed (76 points in both groups), and "needs history" steps are not reliably more history-sensitive. Knowing the action type explains 36% of the variance in instruction sensitivity; adding the probe raises that by 1.6 points. Details: `h5_probe_to_vlm_analysis.md`.

What the experiment does support, and what I recommend anchoring on instead, is in "Strongest claim" below.

## What was executed

| | |
|---|---|
| Audit | Nine checkpoints, data, prompts and scoring code checked on CPU; all prerequisites passed (`checkpoint_audit.md`, `data_integrity_report.md`) |
| Protocol | Frozen before any inference; two dated addenda (`cross_condition_protocol.md`, `prompt_intervention_audit.md`) |
| Smoke test | 120 validation steps; all gates passed (`smoke_evaluation_report.md`) |
| Full run | Lease `crosscond-full-20261126`, 08:05–11:26 UTC, 30 jobs, all exit 0 |
| Reused | The 18 stored native prediction files (9 checkpoints × validation and probe-labelled). Justified by the smoke test: the saved adapters reproduced 1,080 of 1,080 stored outputs exactly |
| New inference | 63 cells, 42,390 generations: 42 text interventions on validation, 12 on the probe-labelled set, 9 image-swap controls |
| Verification | All 63 files present with the expected rows, order, hashes, prompts and adapter hashes (`output_verification.json`); nothing under `lora/` changed |
| GPU | Holder restored and verified after both leases (`gpu_restoration_report.md`) |

Invalid outputs: 68 of 42,390 new generations, 35 of them in one cell (model A, seed 1, given goal + history, where it sometimes answers in prose). All are kept and scored as wrong.

## The matrix

Step accuracy (%), 690 validation steps, mean of three seeds, 95% interval over 137 episodes. Cells of different kinds are not to be ranked against each other.

| Trained on ↓ / given → | Screenshot only | Goal | Goal + history | Step instruction |
|---|---|---|---|---|
| **A** screenshot only | **31.7** (28–35) native | 50.0 (46–54) OOD | 48.9 (45–53) OOD | 75.1 (72–78) OOD |
| **B** goal + history | 30.6 (27–35) ablation | 51.1 (46–56) ablation | **62.2** (58–66) native | 75.4 (72–79) OOD |
| **C** step instruction | 16.7 (14–19) ablation | 36.9 (32–42) substitution | 35.1 (31–39) substitution | **85.4** (82–88) native |

The ablation cells in this table are the "field deleted" version. The pre-registered primary removal (content replaced by `none`) is in the next section. Figure: `cross_condition_visualizations/1_training_by_inference_matrix.png`.

## Within-checkpoint removal (primary outcome)

Paired change in step accuracy on the same steps, seed-averaged, episode bootstrap; per-seed values in brackets.

| Checkpoint | What is removed | Content → `none` (primary) | Field deleted (robustness) |
|---|---|---|---|
| C | step instruction | −74.2 (−70.6 to −78.0) [74.3, 75.4, 72.9] | −68.7 (−64.8 to −72.8) [68.6, 69.4, 68.3] |
| B | goal and history | −35.5 (−31.3 to −39.7) [38.3, 35.1, 33.0] | −31.5 (−27.6 to −35.7) [33.8, 31.4, 29.4] |
| B | history only | −24.7 (−19.7 to −29.6) [24.1, 26.1, 24.1] | −11.1 (−8.0 to −14.0) [13.6, 10.3, 9.4] |
| B | goal only, history kept (exploratory) | −27.3 (−23.4 to −31.2) [28.0, 27.7, 26.4] | not run |

**The two removal methods disagree, most for history, and the pre-registered one is the less trustworthy there.** `Previous actions: none` is what model B saw on the first step of every training episode. On later steps it reads the marker as "the task is starting" and predicts open_app 32% of the time, against 1.5% when the field is simply deleted. So of the 24.7-point loss, about 13.6 points (9.5 to 18.0) is the marker's false signal and about 11 is missing history. I am reporting the primary as registered and flagging that the field-deleted figure is the better estimate of what history contributes. It is also closer to the gap between the separately trained goal-only and goal + history models (5.8 points).

For model C the marker costs 5.5 points more than deletion (3.8 to 7.1): with `Instruction: none` it answers "wait" on 90% of steps; with no field, on 62%.

## Substitution (secondary outcome)

| Checkpoint | Native input replaced by | Accuracy | Floor (native content → `none`) | Native | Share of the loss recovered |
|---|---|---|---|---|---|
| C | goal + history | 35.1 | 11.2 | 85.4 | 32% (27 to 37) |
| C | goal | 36.9 | 11.2 | 85.4 | 35% (29 to 40) |
| C | goal, placed in the instruction slot | 36.5 | 11.2 | 85.4 | 34% (28 to 40) |
| B | goal only | 37.4 | 26.7 | 62.2 | 30% (13 to 45) |
| B | history only (exploratory) | 34.8 | 26.7 | 62.2 | 23% (17 to 29) |
| B | step instruction (OOD) | 75.4 | 26.7 | 62.2 | 137% (124 to 153) |

- Goal + history gives the step-instruction model back a third of what it loses. History adds nothing for it beyond the goal (−1.8, −4.4 to 0.6), and the slot the goal is written in does not matter (−0.3, −1.2 to 0.5).
- The reverse substitution more than works: the goal + history model does better with a step instruction it was never trained on (75.4) than with its own input (62.2), a gain of 13.2 (8.9 to 17.4).
- Recovery differs sharply by action: 85% for typing, 75% for app opening, 27% for clicks, 4% for scrolls (`per_action_analysis.md`).

## Out-of-distribution cells (reported separately)

| Checkpoint | Given | Accuracy | Change from native |
|---|---|---|---|
| A | goal | 50.0 | +18.3 (14.4 to 22.2) |
| A | goal + history | 48.9 | +17.2 (13.7 to 21.0) |
| A | step instruction | 75.1 | +43.4 (39.4 to 47.8) |
| B | step instruction | 75.4 | +13.2 (8.9 to 17.4) |

The screenshot-only model, which never saw any instruction during fine-tuning, uses one when given it. This is the most surprising result of the experiment. These cells vary more between seeds than any others (A with a step instruction: 76.8, 77.7, 70.9).

## Image-swap control (exploratory, reported separately)

Each checkpoint's native text with a screenshot from another episode.

| Checkpoint | Native | Wrong screenshot | Change |
|---|---|---|---|
| A | 31.7 | 6.6 | −25.1 (−21.4 to −28.4) |
| B | 62.2 | 18.0 | −44.2 (−40.1 to −48.1) |
| C | 85.4 | 34.4 | −51.0 (−45.5 to −55.8) |

Reference points that use no input at all: always clicking the median training point scores 6.2%; knowing the true action type and using the best constant argument scores 28.8%.

## Per-seed and per-condition results

**A, trained on screenshot only**

| Inference input | Kind | Seed 1 | Seed 2 | Seed 3 | Mean (95% interval) | Type acc. | Balanced acc. | Macro-F1 | Episode-macro | Median pointer error | Invalid of 2,070 | Source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Screenshot only | native | 32.0 | 31.3 | 31.7 | 31.7 (28.1–35.2) | 70.6 | 47.2 | 48.7 | 26.9 | 0.215 | 0 | stored |
| Goal | OOD | 51.6 | 49.9 | 48.4 | 50.0 (45.8–54.3) | 75.9 | 51.9 | 51.3 | 50.6 | 0.100 | 1 | new |
| Goal + history | OOD | 49.6 | 48.8 | 48.4 | 48.9 (45.2–52.8) | 77.4 | 56.2 | 55.9 | 48.6 | 0.133 | 39 | new |
| Step instruction | OOD | 76.8 | 77.7 | 70.9 | 75.1 (71.6–78.5) | 93.1 | 88.9 | 88.9 | 75.4 | 0.035 | 0 | new |
| Native text, wrong screenshot | image-swap control | 7.0 | 6.8 | 6.1 | 6.6 (4.9–8.5) | 39.2 | 14.2 | 13.7 | 6.0 | 0.458 | 0 | new |

**B, trained on goal + history**

| Inference input | Kind | Seed 1 | Seed 2 | Seed 3 | Mean (95% interval) | Type acc. | Balanced acc. | Macro-F1 | Episode-macro | Median pointer error | Invalid of 2,070 | Source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Goal + history | native | 62.6 | 62.3 | 61.6 | 62.2 (58.2–66.2) | 80.7 | 66.9 | 63.9 | 61.9 | 0.051 | 1 | stored |
| History → `none` | ablation, marker | 38.6 | 36.2 | 37.5 | 37.4 (32.4–43.0) | 51.5 | 42.0 | 34.6 | 43.8 | 0.067 | 2 | new |
| Goal | ablation, field removed | 49.0 | 52.0 | 52.2 | 51.1 (46.0–56.0) | 72.5 | 53.4 | 53.0 | 52.6 | 0.070 | 5 | new |
| Goal → `none`, history kept | ablation, marker | 34.6 | 34.6 | 35.2 | 34.8 (30.9–39.0) | 64.2 | 53.1 | 50.2 | 30.1 | 0.146 | 0 | new |
| Goal and history → `none` | ablation, marker | 24.3 | 27.2 | 28.6 | 26.7 (23.0–30.8) | 54.2 | 45.3 | 45.0 | 23.3 | 0.242 | 0 | new |
| Screenshot only | ablation, field removed | 28.8 | 30.9 | 32.2 | 30.6 (26.7–34.8) | 65.6 | 39.8 | 41.2 | 28.8 | 0.232 | 0 | new |
| Step instruction | OOD | 78.1 | 71.9 | 76.2 | 75.4 (72.0–78.9) | 90.4 | 83.4 | 83.3 | 75.1 | 0.027 | 3 | new |
| Native text, wrong screenshot | image-swap control | 18.4 | 17.7 | 17.8 | 18.0 (14.4–21.8) | 39.4 | 36.2 | 27.0 | 15.6 | 0.458 | 3 | new |

**C, trained on step instruction**

| Inference input | Kind | Seed 1 | Seed 2 | Seed 3 | Mean (95% interval) | Type acc. | Balanced acc. | Macro-F1 | Episode-macro | Median pointer error | Invalid of 2,070 | Source |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Step instruction | native | 85.1 | 85.9 | 85.2 | 85.4 (82.4–88.2) | 95.7 | 94.6 | 94.6 | 85.4 | 0.021 | 0 | stored |
| Instruction → `none` | ablation, marker | 10.7 | 10.6 | 12.3 | 11.2 (8.9–13.5) | 16.6 | 23.1 | 14.3 | 10.0 | 0.034 | 0 | new |
| Screenshot only | ablation, field removed | 16.5 | 16.5 | 17.0 | 16.7 (13.8–19.4) | 37.2 | 31.2 | 24.5 | 14.5 | 0.248 | 0 | new |
| Goal + history | substitution | 35.8 | 33.8 | 35.7 | 35.1 (30.9–39.1) | 50.8 | 45.8 | 38.6 | 39.0 | 0.118 | 3 | new |
| Goal | substitution | 37.1 | 34.9 | 38.6 | 36.9 (32.0–41.7) | 52.9 | 43.0 | 36.1 | 41.2 | 0.090 | 4 | new |
| Goal in the instruction slot | substitution, slot | 37.0 | 35.1 | 37.5 | 36.5 (31.7–41.3) | 52.0 | 43.2 | 35.7 | 40.8 | 0.088 | 5 | new |
| Native text, wrong screenshot | image-swap control | 35.5 | 33.3 | 34.5 | 34.4 (29.9–39.6) | 47.0 | 61.9 | 55.9 | 33.4 | 0.298 | 3 | new |

Latency, peak memory and the probe-labelled cells are in `cross_condition_results.csv` (one row per checkpoint and cell, plus seed-mean rows) and `cross_condition_results.json`.

## Originally-correct subset

Full table and discussion: `originally_correct_subset_analysis.md`. The full sample stays primary.

| Checkpoint and change | All steps | Originally correct: still correct | Originally wrong: now correct |
|---|---|---|---|
| C, instruction → `none` | 11.2 | 10.6 (8.0 to 13.3) | 14.6 (8.8 to 21.1) |
| C, goal + history instead | 35.1 | 36.7 (32.1 to 41.2) | 25.5 (18.1 to 33.2) |
| B, goal and history → `none` | 26.7 | 36.4 (31.1 to 41.6) | 10.9 (8.0 to 14.2) |
| B, history field deleted | 51.1 | 74.1 (69.2 to 78.7) | 13.2 (9.7 to 16.9) |
| A, step instruction added | 75.1 | 87.8 (83.0 to 91.9) | 69.2 (65.1 to 73.6) |

The direction of every conclusion is the same in both views. The subset view misses two things: removal turns some errors into correct answers (model C's default "wait" is right on wait steps), and adding information breaks 12–24% of previously correct steps even when the net effect is a large gain.

## Answers to the ten questions

1. **How much does each model lose without its native information?** C loses 74 points (69 with the field deleted) and keeps 11%. B loses 36 (32) and keeps 27–31%, which is the screenshot-only model's level (30.6 against 31.7; difference −1.1, −4.5 to 2.2). A has no text to lose; with the wrong screenshot it loses 25 and keeps 7%.
2. **Can goal + history substitute for the step instruction?** Partly: a third of the loss overall, most of it for typing and app opening, almost none for scrolling or going back. The substitute is useful on the first steps of a task (+41) and nearly useless after step six (+5).
3. **Can a step instruction compensate for missing goal and history?** Yes, and more. Model B scores higher with a step instruction than with its own input. The exceptions are wait (21% against 66%) and open_app (70% against 81%).
4. **Is the screenshot-only model visual, or just priors?** Visual. With the wrong screenshot it falls to 6.6%, the level of a constant guess, while its mix of predicted action types does not change. Its type choice is partly a prior (type accuracy falls from 71% to 39%, not to zero); its pointing is entirely from the screen.
5. **Which actions depend most on language?** Typing, app opening and going back: 0–9% without text for every model. Then clicking. Scrolling and waiting least: the screenshot-only model gets about half of them.
6. **Which actions benefit most from history?** Scrolling and waiting (27–29 points with the field deleted), the actions that repeat. For app opening, what helps is not the history but the empty-history marker, which tells the model the task is starting.
7. **Do the probe categories predict VLM sensitivity?** Weakly; see the recommendation above.
8. **Does substitution vary across applications or episode types?** By position in the episode, strongly. By episode, no more than the step mix explains (permutation p from 0.11 to 0.89). By application: cannot be tested; the validation set has 41 apps across the 45 episodes where an app can be identified.
9. **Are the dependencies stable across seeds?** Yes. Every primary and substitution contrast has the same sign in all three seeds, and seed spread (SD at most 2.7 points) is smaller than the episode interval. OOD cells vary more (SD up to 4.7).
10. **Strongest claim.** See below.

## Strongest claim supported

**In this controlled setting, accuracy is governed by the information available at inference far more than by the information available during fine-tuning, and the dependence that fine-tuning creates is one-directional.**

- Across the 3 × 4 matrix, the inference input accounts for 86% of the variance in accuracy, the training condition for 5%, their interaction for 9%.
- Of the 53.7-point gap between the step-instruction model and the screenshot-only model, 43.4 points appear as soon as the screenshot-only model is handed the instruction. Only 10.3 are specific to having trained on instructions, and they sit in two actions (scroll direction and wait).
- Training with less does not prevent using more. Training with more removes the ability to act with less: the step-instruction model without its instruction falls below the screenshot-only model (16.7 against 31.7; −15.0, −19.2 to −11.0) and defaults to "wait". The goal + history model, by contrast, falls back to about the screenshot-only level (30.6 against 31.7 with the fields deleted).

Learned versus inherent dependence, kept apart: typing and app opening are impossible without text for every model, so that dependence is in the task. Clicking and scrolling without text are done by A at 33% and 52% and by C at 5–14% and 0%, so C's failure there is learned.

## Is our distinctive contribution supported?

| Claimed contribution | Supported? | Evidence and the main caveat |
|---|---|---|
| A controlled screenshot-only trained policy | **Yes** | 31.7% with no text, shown to be visual by the image swap. It also follows instructions it never trained on. Caveat: that ability must come from the base model, which may have seen similar GUI data in pre-training; one backbone cannot show it is general |
| A complete information-dependency profile | **Yes, for one model and dataset** | Six action types under every input, with intervals. "back" (29 steps) and "long_press" (1) are too small to interpret |
| Goal versus history versus step-instruction substitution | **Yes** | Recovery fractions by action and by position. Caveat: model C's substitution inputs are also a format it never saw; the slot variant shows format is not what limits the goal (−0.3), but there is no such check for history |
| Separating information removal from prompt-format change | **Yes, and it is the most transferable finding** | `none` versus deleted field differ by 4 to 14 points, with a mechanism visible in the predictions. Prior removal studies use one method each. Caveat: it also means our own registered primary is contaminated for history |
| Probe predicts fine-tuned VLM sensitivity (H5) | **No, only weakly** | See the recommendation |

After the novelty correction, none of this is "first to remove instructions". What is distinctive is the controlled design (one backbone, one dataset, matched training, three seeds, intervals), the screenshot-only policy, the asymmetry result, and the removal-method result.

## Limitations

- **One backbone, one dataset, 137 validation episodes.** Intervals are ±3–5 points. Nothing here shows the pattern holds for another model.
- **Not converged.** The checkpoints are from 2,000 updates on 4,000 steps with validation loss still falling. More training could change how much each model depends on its input.
- **Not the official metric.** Offline single-reference matching with a 0.14 pointer tolerance; not comparable with published AndroidControl numbers.
- **History is text only.** Three previous actions, no previous screenshots.
- **No missing-information marker is neutral.** Both removal methods change something besides the information, in different ways.
- **OOD cells mix two things:** new information and a new prompt layout. Their gains are lower bounds on what the information is worth.
- **The base model's pre-training is uncontrolled.** Qwen2.5-VL was trained on GUI data; the screenshot-only adapter's ability to use instructions is inherited, not learned here.
- **Prior-work numbers** in the correction file come from a search agent's reading and have not been re-read by me.
- **Dataset property:** the typed text and app name are usually written in the goal and the instruction, so substitution working for those two actions is partly copying.

## Next stage (nothing started)

1. **Wrong-instruction control.** Designed, donor pairing built and audited on CPU, not run. 21 cells, 14,490 generations, 4.3 GPU-hours, about 69 minutes of holder downtime. It is needed for one claim: that the models follow what the text says when it conflicts with the screen. `wrong_instruction_feasibility.md`. **Waiting for your review.**
2. **A second backbone or dataset.** The asymmetry claim is the paper's centre and currently rests on one of each. A second dataset needs nine training runs (about 20 GPU-hours) plus evaluation (about 13). A second backbone needs a model download, which is not currently authorised.
3. **A removal method that is neutral for history.** For example a marker that was never a training-time signal, to pin down the history effect between the two current estimates.
4. **Drop H5 as a headline.** Keep it as a negative result with the one prediction that held.
5. **Literature.** Versioned correction written (`../literature_correction_v2_20261126.md`); the originals are preserved. Agent-ScanKit, GUIOdyssey Table 8, AndroidControl Appendix E and OmniGUI need to be re-read at source before citation.

## Files

| File | Content |
|---|---|
| `checkpoint_audit.md`, `data_integrity_report.md` | Phase 0 audits |
| `cross_condition_protocol.md`, `prompt_intervention_audit.md` | Frozen protocol and intervention controls |
| `smoke_evaluation_report.md` | Smoke test and gates |
| `cross_condition_results.json`, `cross_condition_results.csv` | Every cell, contrast, interval |
| `supplement_results.json` | Originally-correct subsets, predicted types, H5 |
| `per_action_analysis.md`, `episode_level_analysis.md` | Action and episode analyses |
| `originally_correct_subset_analysis.md` | Subset analysis |
| `h5_probe_to_vlm_analysis.md` | Probe-to-VLM association |
| `wrong_instruction_feasibility.md`, `wrong_instruction/` | Next-experiment design and pairing audit |
| `novelty_check.md`, `../literature_correction_v2_20261126.md` | Prior work and corrected framing |
| `cross_condition_visualizations/` | Six figures (PNG and SVG) |
| `gpu_restoration_report.md`, `output_verification.json` | Lease lifecycle and output checks |
| `predictions/` | Raw outputs, one file per checkpoint, input and evaluation set |
