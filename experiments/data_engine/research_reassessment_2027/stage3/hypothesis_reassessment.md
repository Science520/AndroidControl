# H1–H4 after the format-shift control

28 November 2026. This uses everything measured so far: the cross-condition matrix, the wrong-instruction run, today's format-shift control, and two CPU analyses done today (`determinacy_audit.json`, `h1_h4_exploratory.json`). The proposed training runs (mix50, lowlevel) have not been run, so H1 and H3 are assessed without them.

Three labels are used throughout. **Established:** measured with intervals on three seeds under a protocol fixed in advance. **Exploratory:** computed after seeing the data, or on too few units to test. **Interpretation:** a reading of the numbers that has not itself been tested.

All results are for one model (Qwen2.5-VL-3B with LoRA), one dataset (AndroidControl), 690 validation steps, and offline matching rather than the official metric.

A = trained on the screenshot only; B = trained on goal + previous actions; C = trained on the step instruction.

## Summary

| Hypothesis | Status today | What the evidence says |
|---|---|---|
| H1 Determinacy predicts dependency | **Not established.** Consistent across two fields; the simple form is not supported across action types | The more determining field (step instruction) leaves a deficit and the less determining one does not. Within C, the deficit sits only where the screen alone could have supplied the action. |
| H2 Missing information versus format shift | **Established for the layouts tested** | Layout changes cost 0–3 points; removing the information costs 35–74. |
| H3 Training input changes conflict handling | **Established for the two endpoints** (0% and 100% instruction exposure); dose and mixed context untested | C answers "wait" to 73% of wrong click instructions, A to 10%. Both follow the wrong instruction's action type more than 60% of the time. |
| H4 Substitutability follows redundancy | **Exploratory support** | The goal restores typing and app-opening, where it contains the typed text or app name in about 90% of steps, and little else. |

## H1 Context determinacy

**The predictor, measured without any of our models** (text-only classifier, cross-validated by episode, 4,000 training steps; `determinacy_audit.json`):

| Field alone | Action type correct | Action type correct, clicks excluded | Full non-pointer action correct |
|---|---|---|---|
| Goal + history | 57.4% | 42.4% | 24.0% |
| Step instruction | 88.4% | 81.1% | 49.4% |

The majority class (click) is 61.3%, so goal + history is below the majority baseline on action type.

**Established.** With no text, C is 15.0 points below A on the identical prompt (−19.2 to −11.0). B is level with A (−1.1; −4.5 to 2.2). The more determining field goes with the deficit. This is two training conditions, so it shows a direction and cannot show a relationship.

**Exploratory: the simple form of H1 does not hold across action types.** The step instruction determines every action type about equally (93–99%), except "wait" (7%), yet C's deficit is not spread evenly:

| Action (steps) | Step instruction determines the type | A, no text | C, no text | C minus A |
|---|---|---|---|---|
| click (420) | 93% | 33.1 | 14.1 | −19.0 (−22.8 to −14.9) |
| scroll (86) | 97% | 52.3 | 0.0 | −52.3 (−67.1 to −33.7) |
| type (53) | 93% | 9.4 | 9.4 | 0.0 (−3.5 to 3.6) |
| open app (45) | 98% | 3.0 | 0.0 | −3.0 (−8.3 to 0.0) |
| back (29) | 99% | 5.7 | 0.0 | −5.7 (−15.7 to 0.0) |
| wait (56) | 7% | 47.6 | 90.5 | +42.9 (30.1 to 56.5) |

The whole 15-point deficit is clicks (−11.6 of it) and scrolls (−6.5), partly offset by "wait" (+3.5). Typing, app-opening and "back" show none, because the screenshot-only model cannot do them either.

**Interpretation.** Two things seem to be needed for a deficit: the trained field decides the action, and the screen alone could have supplied it. Where the screen carries nothing (which app to open, what to type), there is nothing to lose. And C's gain on "wait" is a default, not a skill: with no instruction it answers "wait" about 90% of the time. "Wait" is the one action its training instructions do not signal, so "no usable instruction → wait" is a pattern its training data would teach. This refinement was formed after seeing the table and needs its own test.

**What would test it.** The lowlevel run (goal + history + step instruction): H1 predicts a deficit like C's when the step instruction is removed, since the step instruction still decides the action. The mix50 run: a deficit between 0 and −15. GUIOdyssey: see below.

## H2 Missing information versus format shift

**Established** (`format_shift_results.md`). With content intact, renaming, reordering or relabelling the field costs C 0.0–0.4 points (every upper bound below 1) and B 0.1–3.1 (upper bound 5.4). Removing the content at the native layout costs C 74.2 and B 35.5. Both pre-registered rules are met for C; for B "separable" is met and "negligible" is not, because the reorder interval reaches 5.4.

**Decomposition of the loss when the trained text is deleted:**

| | C, instruction deleted | B, goal and history deleted |
|---|---|---|
| Total loss from native | 68.7 (64.8 to 72.8) | 31.5 (27.6 to 35.7) |
| Information no model has without the text (native minus A's native) | 53.7 (50.2 to 57.5) | 30.5 (26.1 to 35.1) |
| Learned in fine-tuning (A minus this model, both with no text) | 15.0 (11.0 to 19.2) | 1.1 (−2.2 to 4.5) |
| Layout change with content intact, largest of three | 0.4 (−0.1 to 0.9) | 3.1 (0.7 to 5.4) |

The first two components sum to the total by construction. The layout row is a separate measurement and is not part of that sum.

**Also established, from earlier runs:** how absence is written matters more than how the field is labelled. Writing `none` instead of deleting the field changes accuracy by 4 to 14 points (C −5.5; B's history −13.6), against 0–3 for a renamed or moved field.

**Not separated.** The 15 points labelled "learned" still mix two things: a dependency on the instruction, and a response to a prompt shape C never saw (no field at all). No inference-only control can split these. mix50 is the test, and it changes both at once, which its design note states.

## H3 Conflict handling

**Established** (wrong-instruction run, mismatched pairing, three seeds; A and C differ only in training input):

| Given a wrong step instruction | A (never saw instructions) | C (trained on them) |
|---|---|---|
| Still produces the true action | 9.6% | 6.6% |
| Takes the wrong instruction's action type | 61.4% | 64.3% |
| Carries out the full wrong action (non-click donors) | 46.6% | 75.9% |
| Answers "wait" to a wrong click instruction | 10% | 73% |
| Follows a wrong scroll direction | 63% | 94% |

So training on instructions changes conflict behaviour in two ways: more complete execution of the wrong instruction when it can be executed, and a "wait" response when its target is not on the screen. Following the instruction's action type is already present without any instruction training.

**Interpretation.** The "wait" response looks like the same learned default seen under H1, triggered by an instruction that does not fit the screen as well as by a missing one. Whether it is a useful applicability check or a blind fallback is not settled: it is correct only when the right action happens to be "wait".

**Untested.** Whether the effect scales with exposure (mix50). Whether it survives when a correct goal and history sit in the same prompt as the wrong instruction (lowlevel). Neither model has been tested for *detecting* a conflict as such; the action space has no refusal.

## H4 Context substitutability

**Exploratory** (`h1_h4_exploratory.json`). Giving C the goal in place of the step instruction:

| Action (steps) | Typed text or app name is in the goal (training steps) | C, no text | C, goal | C, native | Share of native recovered | C given goal minus A given goal |
|---|---|---|---|---|---|---|
| type (53) | 89.6% | 9.4 | 75.5 | 97.5 | 75% | +3.1 (−5.2 to 11.3) |
| open app (45) | 85.7% | 0.0 | 56.3 | 89.6 | 63% | −8.9 (−19.6 to 0.9) |
| click (420) | – | 14.1 | 32.5 | 83.7 | 26% | −16.2 (−21.4 to −11.0) |
| scroll (86) | – | 0.0 | 7.4 | 87.6 | 8% | −46.5 (−64.0 to −23.3) |
| back (29) | – | 0.0 | 0.0 | 100.0 | 0% | −8.0 (−15.8 to −2.6) |

Where the goal contains the argument, substitution works and C does as well as a model that never trained on text. Where it does not, substitution fails and C stays below A.

Two cautions. First, I chose "argument present in the goal" as the redundancy measure after seeing these results; the measure I computed first (action type predictable from the goal text) does not track recovery (rank correlation 0.26 over six action types). Second, AndroidControl cannot test this within an action: only about one typing step in ten lacks the typed text in the goal.

The reverse direction: B given the step instruction instead of goal + history scores 75.4, above its native 62.2. The step instruction more than replaces what B was trained on.

## Does GUIOdyssey give a different prediction?

The directive asks this before any second-dataset training. GUIOdyssey's own Table 8 already shows the aggregate asymmetry (trained on low-level, tested on high-level: 29.4 against 75.8), so repeating that would add nothing. The dataset differs from AndroidControl in three ways that our hypotheses turn into predictions Table 8 cannot answer.

| Property (4,000-step training subsets) | AndroidControl | GUIOdyssey |
|---|---|---|
| Step instruction determines the action type, clicks excluded | 81% | 95% |
| Goal + history determines it | 42% | 28% |
| Typed text appears in the goal | 90% of typing steps | 40% |
| "Wait" action | yes | no |
| Step instructions written by | people | GPT-4o with the true action in view |

Predictions, fixed here before any GUIOdyssey model exists:

- **G1 (H1).** With no text, the step-instruction model falls below the screenshot-only model on the identical prompt (interval excluding zero); the goal + history model stays within 5 points of it. Refuted if the step-instruction model shows no deficit.
- **G2 (H4), the sharpest.** On the 114 typing steps of the development set, the goal restores typing for the step-instruction model on the 48 steps whose goal contains the typed text and not on the 66 where it does not: a difference of at least 30 points. Overall typing recovery is below AndroidControl's 75%. Refuted if recovery is similar in the two groups.
- **G3 (H3), open.** There is no "wait" to fall back on. Either another action takes its place (my guess would be "complete" or "home"), or the wrong click is attempted on the screen. I do not have a basis for predicting which, so this is recorded as a question. In both cases the screenshot-only model should follow a wrong instruction's action type at a rate near AndroidControl's 61%; refuted if it ignores instructions.

**Decision.** The second-dataset experiment is scientifically justified, and not a replication, provided it includes a screenshot-only model, the wrong-instruction evaluation and the G2 split. It should come after mix50 and lowlevel, because their result decides whether a mixed condition belongs in the GUIOdyssey design. The GPT-written step instructions remain a limit: they were generated from the action, so their 95% determinacy is partly built in, and results for that condition are not equivalent to AndroidControl's.

Cost if approved later: nine runs (three conditions, three seeds) plus cross-condition and wrong-instruction evaluation on 1,000 development steps, about 30–46 GPU-hours and 9–12 hours of holder downtime. Nothing has been launched, and the sealed test episodes stay sealed.
