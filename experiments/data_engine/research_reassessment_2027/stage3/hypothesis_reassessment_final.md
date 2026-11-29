# H1–H4: final status after mix50 and lowlevel

28 November 2026. Supersedes `hypothesis_reassessment.md` (written this morning, before the two new conditions). Numbers and intervals are in `cross_condition_results.md`; this file states what they do and do not support.

Scope of every statement: Qwen2.5-VL-3B with LoRA, AndroidControl, 690 validation steps, three seeds, 2,000 updates, offline matching. A = screenshot only, B = goal + history, C = step instruction, M = mix50, L = goal + history + step instruction.

## Summary

| Hypothesis | Status | One-line reason |
|---|---|---|
| H1 Context determinacy predicts dependency | **Simple form refuted; a narrower form supported** | Dependency follows the field that decides the action (L), but disappears with half exposure although the field is just as decisive (M) |
| H2 Missing information, format shift and learned behaviour are separable | **Supported** | Layout 0–3 points; content 35–74; the learned part is removed by exposure and transfers to an unseen way of writing absence |
| H3 Training input changes conflict handling | **Supported for one behaviour, refuted for another** | Instruction training adds a "wait" response to instructions that do not fit the screen; it does not change how often a wrong instruction is followed, and a correct goal does not protect |
| H4 Substitution follows redundancy | **Not established** | The pre-registered primary test is met in one of the two new models; the cleanest metric cannot be tested on this dataset |

## H1 Context determinacy

**What was predicted in advance** (`training_experiments_design.md`):

| Question | Counted as support | Counted as refutation | Outcome |
|---|---|---|---|
| Does exposure change dependency? (M's gap to A with no text) | between 0 and −15, or at 0 with native accuracy near C's | at −15 or worse | **−1.0 (−2.6 to 0.5), native 1.0 below C.** Support, by the second branch: the dependency is removable at little cost |
| Is C an unusual condition? (L with the step instruction deleted) | falls near or below B's 62.2 with a "wait" default | keeps B-level accuracy | **43.1, with "wait" on 31.6% of non-wait steps.** Support: C is not unusual |

**Supported.**
- The dependency attaches to the field that decides the action. L was trained with goal, history and step instruction together. Removing the step instruction costs it 44.6 points; removing goal and history costs 3.4. With goal and history alone it is 19.1 points below B and 5.8 below A, which never saw text.
- The dependency is learned, not a limit of the model: M, trained on the same steps in the same order, shows none (−1.0 against A).

**Refuted.**
- "The more a field determines the action, the more the model depends on it" as a general rule. In M the step instruction is exactly as decisive as in C whenever it is present, and M has no deficit without it. Determinacy explains which field captures the dependency when the model is never asked to act without it. It does not predict dependency once training includes that case.
- A graded dose-response. With three points (0%, 50%, 100%) the 50% model sits at the 0% end without the instruction and at the 100% end with it. No trend between the endpoints was observed, so none is claimed. Whether a much smaller share (say 5–10%) would suffice is not known.

**Still exploratory.** Within C, the deficit is confined to clicks and scrolls, the actions a screenshot-only model can partly do. M's by-action gaps are all within noise, which is consistent but adds no test.

**Narrower statement the evidence supports.** A fine-tuned agent becomes dependent on a context field when (a) that field decides the action in training and (b) training never requires acting without it. Both conditions were varied here; each alone does not produce the deficit (B fails (a); M fails (b)).

## H2 Missing information versus format versus learned behaviour

**Supported.**
- Format: renaming, reordering or relabelling with content intact costs 0.0–0.4 points (C) and 0.1–3.1 (B); removing content costs 74.2 and 35.5 (pre-registered rules: both met for C; "separable" met and "negligible" narrowly missed for B).
- Learned part: C's 15.0-point deficit without text is absent in M.
- This morning's open point was whether that deficit was a response to a prompt shape C had never seen. M answers it in part: on `Instruction: none`, a form M also never saw, M scores 28.7 against C's 11.2, and only 2.0 below its own trained form (−4.2 to 0.4). What M learned is to act without the instruction, not just to recognise one layout.

**Limits.**
- M's training changed two things at once: it saw the no-field layout, and it had to act without the instruction. The `none` result speaks against a pure layout reading; it does not isolate the two.
- The coverage is narrow. On inputs M was not trained on it is still behind: 4.5 points below A with the goal (−8.6 to −0.9) and 15.5 below B with goal + history.

**Decomposition, C with the instruction deleted** (unchanged from this morning): total 68.7 = 53.7 that no model has without the text + 15.0 learned. For L with the step instruction deleted and goal and history kept: total 44.6 = 25.5 that B does not have either (L native 87.7 minus B native 62.2) + 19.1 learned (B minus L on the identical prompt).

## H3 Conflict handling

**Supported: instruction training adds a "wait" response to instructions that do not fit the screen.** Given a wrong click instruction, "wait" is the answer in 10.5% of cases for A, 72.9% for C, 59.1% for M and 57.5% for L (with its true goal and history present). In M this response is separate from missing context: 1.7% "wait" with no text, 54.3% with a wrong click instruction, 1.2% with the true instruction.

**Refuted: that training input changes how often a wrong instruction is followed.** The wrong action type is taken in 61.4% (A), 64.3% (C), 62.7% (M) and 70.6% (L, alone). M minus C is −1.6 (−4.6 to 1.1); M minus A is +1.3 (−5.7 to 8.7). The pre-registered question for M was whether its "wait" share differs clearly from C's: it does, by 13.8 points (−22.4 to −6.9), but M remains far closer to C than to A.

**New, and the most important conflict result.** A correct goal and history in the same prompt do not protect L. On the 246 non-wait steps L solves from goal and history alone, a wrong step instruction leaves the true action in 11.5% (5.9–18.7). If the wrong instruction can be carried out on any screen, L carries it out in full in 70.6% and keeps the true action in 3.4%. Across all steps the correct goal and history lower following by 13.4 points (−20.6 to −7.0), and that share goes mostly to "wait" (+20.8), not to the right action (+5.4).

**Is "wait" a useful applicability check or a default?** Both descriptions fit part of the evidence, and neither fully.
- For it being a check: in M and L it is selective. It is rare for a true instruction, rare for a wrong instruction that can be done anywhere, and common only when the instructed element is absent.
- Against it being useful: it compares the instruction with the screen, not with the goal; it does not lead to the right action even when the goal supplies it; and in C and L it also fires when the instruction is merely missing (59.6% and 19.7% with no text).
- It is not conflict detection in any sense the experiments can verify. The action space has no way to report a conflict.

**Unresolved.** Near-miss conflicts (a wrong element on the same screen). Whether any of this holds on a dataset without a "wait" action. B under the mismatched pairing was not run.

## H4 Substitution and redundancy

**Not established.** Rules fixed before any new checkpoint existed (`h4_preregistration.md`): at least 10 points with an interval excluding zero, in both M and L.

| Test | M | L | A (control) |
|---|---|---|---|
| Clicks, goal given: high minus low instruction–goal overlap | 9.8 (0.0 to 19.7), missed | 18.3 (9.5 to 27.2), met | 2.8 (−7.0 to 12.8) |
| Clicks, goal given: goal + history predicts the type, yes minus no | 11.8 (1.7 to 21.2), met | 8.3 (−0.6 to 17.7), missed | 8.2 (−1.3 to 17.7) |

Each metric passes in one model and misses in the other, so the hypothesis is not confirmed on the terms I set.

**Cannot be tested here.** "The goal substitutes where it contains the typed text or app name" has 7 validation steps on the "no" side.

**Post hoc.** Measured as the gain from adding the goal, the effect of overlap is large and the same in all five models (23–31 points, every interval excluding zero), including A. If that holds up, substitution is governed by the information the fields share and not by what fine-tuning did. It was found after looking at the results and is labelled as such.

## What changed since this morning

| This morning | Now |
|---|---|
| H1 rested on two conditions | Five conditions; the simple form is refuted, a two-part condition is supported |
| "Field absent" and "information absent" could not be separated | Partly separated: the ability to act without the instruction transfers to an unseen absence marker |
| H3 established at two endpoints | The "wait" response and instruction-following come apart; a correct goal does not protect |
| H4 exploratory | Pre-registered test run: not established |
| "Is C unusual?" open | No: the standard low-level setting behaves the same way |

## Claims by confidence

**Established here (three seeds, intervals, protocol fixed in advance):**
1. Training with a step instruction in every example leaves the agent below a no-text-trained agent whenever the instruction is absent, including when goal and history are present and were part of training.
2. Showing the instruction in half of the examples removes that deficit for about one point of native accuracy.
3. That protection covers the conditions trained on and only partly the others.
4. Layout changes with content intact cost 0–3 points.
5. All five models take a wrong instruction's action type 57–71% of the time; the one never trained on instructions does so 61%.
6. A correct goal and history do not prevent this.

**Interpretations, not tested as such:** that "wait" works as a screen–instruction applicability response; that the deficit needs both a decisive field and no practice without it; that substitution is governed by shared information.

**Failed or withdrawn:** H1 in its simple form; a graded dose-response; H4 under its pre-registered test; and, from earlier stages, decisive data selection, the probe-to-VLM link (H5), and the original novelty claim.
