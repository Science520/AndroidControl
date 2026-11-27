# Dataset opportunity audit

Scope: only data already on disk was measured. That is the full AndroidControl train and validation pools. **No test data was read.**
Every count is a machine count over publisher data; nothing is human-verified unless it says so.
Scripts and raw outputs: `audit/natural_audit.py` (`natural_counts.json`, `natural_probes.json`), `audit/state_breakdown.py`, `audit/sufficiency_selection_pilot.py`.

## 1. What is on disk, per dataset

| Dataset | On disk | Official train / validation | Usable instructions | Licence (publisher card) | Status of the five opportunities |
|---|---|---|---|---|---|
| AndroidControl | Full, verified (20/20 shards) | 13,389 episodes / 73,589 steps train; 137 / 690 validation; 1,525 / 8,336 test sealed | Goal and step instruction on every step: 12,659 distinct goals, 32,083 distinct step instructions | Apache-2.0 on the card; the paper datasheet mentions non-commercial use | Measured below |
| AITW | 527 converted records (478 train, 49 validation) | Not acquired (official splits exist) | Goal only, no step instructions | Not confirmed for the data itself | Not measurable at this size |
| AMEX | Publisher sample only (5 steps) | Not acquired (94 GB) | Not measured | CC-BY-4.0 | Not measured |
| Uni-GUI-OpenMobile | Publisher sample only (36 steps) | Not acquired (9.4 GB) | Not measured; machine rollouts, overlaps AndroidWorld tasks | Apache-2.0 | Not measured |
| CMGUI | Metadata only | Not acquired (175 GB); Chinese instructions | Not measured | CC-BY-4.0 | Not measured |
| MobileViews | Metadata only | Not acquired (475 GB) | Many screens have no task instruction | MIT | Not applicable to instruction-conditioned questions |
| MemGUI-3K | Metadata only | Not acquired (49 GB) | Not measured | Apache-2.0 | Not measured |

For the six datasets not on disk I report nothing about repeated states, paraphrases or history dependence, because I did not measure them. Only AndroidControl can carry the paper on the current timeline. A second dataset is an optional robustness check (see the timeline).

## 2. Opportunity 1: natural repeated states (AndroidControl train)

| | Exact bytes | Pixel-near-identical (dHash ≤ 2 of 256 bits, single-linkage clusters) |
|---|---|---|
| State groups with ≥ 2 steps | 471 | 6,697 |
| Groups spanning ≥ 2 episodes | 213 | 4,307 |
| Steps in those cross-episode groups | 462 | 12,612 (17% of train steps) |
| Episodes touched | 198 | 6,997 |
| Cross-episode groups with a different-instruction and non-equivalent-action pair | 50 | 3,249 |
| Cross-episode pairs: different instruction, non-equivalent action | 145 | 94,019 |
| Cross-episode pairs: different instruction, equivalent action | 52 | 7,314 |

The large pixel-near number is misleading on its face. Breakdown of the 94,019 contrast pairs:

- **74,870 (80%) are two different "open app" actions on a launcher-like screen.** The largest cluster has 354 steps. These are genuine same-state, different-intent pairs, but trivial.
- **8,988 are tap versus tap**, spread over 1,589 state groups, 4,448 steps and 3,246 episodes. This is the non-trivial supply.
- 3,980 of the 4,307 groups have four steps or fewer.
- "Same layout, different content" and "same app, different screen" are not counted as the same state anywhere here. Embedding similarity is not used.

Human evidence: in Project 12 you reviewed 44 same-screen, different-target candidates on exact or pixel-near states and approved 40 (91%; one annotator). So the pixel-level tier is mostly sound, and the earlier 98.6% embedding-only tier is the part to discard.

**Verdict.** Enough for an evaluation slice or an analysis table (about 1,600 non-trivial groups). Not enough, and too skewed, to be the training signal of a paper.

## 3. Opportunity 2: natural paraphrases

- 5,902 step-instruction strings recur in two or more episodes, covering 41,082 steps (56%). The top ones are generic ("go back to the previous page" in 666 episodes, "click on the search bar" in 440). These are repeated strings on different screens, not paraphrases.
- Strict natural paraphrases (same pixel-level state, cross-episode, equivalent action, different wording): 7,314 pairs, but only 52 on byte-identical screens. Most pixel-near ones are again launcher screens.
- 497 goal strings are shared by 1,227 episodes. Among the 1,206 same-goal episode pairs, 98 have an equivalent action sequence, 814 differ in length, 134 differ in action types and 160 differ in targets or text.

**Verdict.** Natural paraphrase supply on a controlled state is small. The earlier finding stands: only 40 candidate groups with two intents × two wordings on pixel-level states. A paraphrase-invariance paper would need authored or generated paraphrases, which you want to avoid.

## 4. Opportunity 3: alignment score as a data-quality signal

- AndroidControl has **no source quality labels**, so "alignment predicts annotation quality" cannot be validated without a human audit.
- Against synthetic mismatches the score works: the correct action ranks above same-episode alternatives with mean percentile 0.89 (train, out-of-fold) and above random alternatives with 0.96.
- As a predictor of anything useful for training it does not work. AUC of the out-of-fold alignment rank for "probe gets the step right with the step instruction": 0.47. For "instruction needed (screen-only probe wrong, full probe right)": 0.52. Instruction length scores 0.49 and 0.54 on the same two targets.
- Selection by alignment ("quality") in the earlier probe benchmark: +0.1, +2.0, +0.7 and +1.9 points over random at 2/5/10/25% with step instructions, every interval including zero, and −3.2 points with goal instructions at 10%. So the summary "quality selection performed better than random" overstates it. It is indistinguishable from random.
- Calibration: expected calibration error 0.06 with 15 negatives, rising to 0.15 with 1,023. Top-1 falls from 72% to 34% over the same range, and to 33% with hard screen-neighbour negatives.
- Cross-application generalisation was not tested: the converted records carry no app identifier (see §8).

**Verdict.** Reject as a paper direction.

## 5. Opportunity 4: history dependence, and what each step depends on

Method: small probes on frozen Qwen2.5-VL embeddings, cross-fitted by episode on train, with nested inputs. A step is assigned to the first input set under which the probe gets it right (correct action type, and for pointer actions the point within 0.14 of the source point).

| First sufficient input | Share of 73,589 train steps |
|---|---|
| Screen alone | 24.5% |
| + episode goal | 11.2% |
| + three previous steps | 13.0% |
| Step instruction | 22.2% |
| Not resolved by the probe | 29.2% |

Independent check on the 137 validation episodes (three seeds, step accuracy with 95% episode-bootstrap interval):

| Input | Step accuracy |
|---|---|
| Screen only | 22.3% [19.3, 25.5] |
| Screen + history, no instruction | 32.5% [29.1, 36.3] |
| Screen + goal | 29.0% [25.4, 32.9] |
| Screen + goal + history | 37.0% [33.1, 41.1] |
| Screen + step instruction | 60.4% [56.3, 64.8] |

What this shows:

- A quarter of steps are solved from the screenshot alone. History without any instruction beats the goal without history.
- History adds about 8 points under goal instructions and nothing measurable under step instructions (+0.3 [−1.9, +2.6]), as found before.
- By action type: 60% of "type" steps and 37% of "open app" steps are screen-sufficient; 59% of "back" steps need the step instruction; 41% of taps and 44% of waits are unresolved by the probe.
- **Caveats.** The unresolved 29% reflects the probe's weak point regression as much as the data. Per-step labels are noisy: 10–16% of steps flip between two seeds, so labels must be averaged over seeds before use. These are frozen-feature probes, not a fine-tuned agent.
- Earlier candidate lists do not capture this: of the 1,395 "history-dependent" machine candidates, history resolved 73–85 pairs.

**Does choosing data by this profile help?** Pilot at matched record budgets. The pool is 58,438 train steps; evaluation is on 15,151 held-out train steps from 2,735 other episodes, replicated on the official validation pool; three seeds. Difference from random in step-accuracy points, with 95% interval:

| Selector | Step instruction, 5% / 10% / 25% | Goal + history, 5% / 10% / 25% |
|---|---|---|
| Screen-sufficient steps only | −2.0 / −3.7 / −6.7 | +4.0 / +2.2 / +1.1 |
| Screen-insufficient steps only | −3.2 / −2.2 / −4.2 | −3.1 / −6.7 / −6.5 |
| **Decisive** (screen probe wrong, full-input probe right) | **+2.0 [1.5, 2.4] / +3.7 [3.3, 4.2] / +2.1 [1.6, 2.5]** | **+7.9 [7.4, 8.5] / +6.6 [6.1, 7.1] / +4.9 [4.4, 5.3]** |
| Random with the same action-type mix as "decisive" | −1.6 / −0.5 / −1.6 | +4.9 / +2.5 / +1.9 |
| Half decisive, half random | +0.7 / +2.3 / +0.7 | +4.9 / +4.2 / +3.1 |
| Half history-decisive, half random | n/a | +4.8 / +3.8 / +2.9 |

On the official validation pool the "decisive" selector is +3.7 / +4.1 / +2.4 (step instruction) and +9.3 / +6.0 / +4.9 (goal + history), all intervals above zero.

This is the first selector in this project that beats random, and it beats its own action-type-matched control by 3 to 4 points, so the gain is not just class rebalancing. Three limits:

1. **A control is missing.** "Decisive" also requires the full-input probe to be right, which is a model-agreement filter of the kind GUI-Libra already uses. The pilot has no "agreement only" selector, so I cannot yet say how much of the gain comes from instruction dependence. This is the first thing to run.
2. The same probe family both labels and is evaluated. Transfer to a fine-tuned VLM is untested.
3. Removing screen-sufficient steps without the agreement condition hurts, so the simple story "drop the easy shortcut examples" is false.

## 6. Opportunity 5: natural action alternatives

Same-goal episode pairs (1,206) mostly differ in length (814). Only 98 have equivalent sequences. Different lengths and targets across different screens are not evidence of different intents, and nothing here separates valid alternatives from noise without human judgement. The literature reports about 2.95 valid actions per step on a mobile benchmark, which biases any loss-based value estimate.

**Verdict.** Real, but not usable as a training signal without annotation. Keep as a limitation to state.

## 7. Summary of the five opportunities

| Opportunity | Natural supply in AndroidControl train | Manual review needed to use it | Verdict |
|---|---|---|---|
| Repeated states with different intents | ~1,600 non-trivial groups (tap vs tap); 80% of pairs are launcher screens | Small audit (91% approval so far) | Evaluation slice only |
| Paraphrases | 52 pairs on identical screens; 40 two-by-two groups | High | Reject |
| Alignment as quality | Score exists for all steps | Needs quality labels that do not exist | Reject |
| What a step depends on (screen, goal, history, step instruction) | Every step, both instruction levels, no annotation | Small sanity audit only | **Strongest** |
| Action alternatives | 1,206 same-goal pairs, mostly different lengths | High | Limitation, not a contribution |

## 8. Leakage and gaps to close before any training

- Train/validation/test screen overlap was removed at the exact-byte level earlier; 199 of 826 validation screens are still within 2 dHash bits of a train screen, so results should also be reported on the strict subset.
- The converted records have no app identifier. Cross-application analysis needs the package name from the source accessibility trees, re-extracted for train and validation only (CPU job with the existing parser).
- The internal held-out fold used in the pilot is drawn from train episodes at random, so it shares apps with the pool. It measures in-distribution efficiency only.
