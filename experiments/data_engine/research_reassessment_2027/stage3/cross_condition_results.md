# Cross-condition results: five training conditions

28 November 2026. Source: `ctx_results.json`, produced by `ctx_analyse.py` from the earlier prediction files (unchanged) and the new run `ctx_20261128b`.

**How to read every number.** Step accuracy on the 690 AndroidControl validation steps (137 episodes), mean of three seeds, with a 95% episode-bootstrap interval in brackets; differences are paired on the same steps. Wrong-instruction cells use a two-way bootstrap over the recipient and donor episodes. Invalid outputs count as wrong. Matching is offline with a 0.14 pointer tolerance, not the official metric. One model (Qwen2.5-VL-3B with LoRA), one dataset, 2,000 updates.

| Model | Trained on |
|---|---|
| A | screenshot only |
| B | goal + previous actions |
| C | step instruction |
| M (new) | step instruction in half of the examples, nothing in the other half |
| L (new) | goal + previous actions + step instruction (the usual low-level setting) |

## 1. Full matrix

Rows: training condition. Columns: what the model is given at inference. Bold: the model's own training input.

| | No text | Goal | Goal + history | Step instruction | All three |
|---|---|---|---|---|---|
| A | **31.7** (28.1–35.2) | 50.0 (45.8–54.3) | 48.9 (45.2–52.8) | 75.1 (71.6–78.5) | not run |
| B | 30.6 (26.7–34.8) | 51.1 (46.0–56.0) | **62.2** (58.2–66.2) | 75.4 (72.0–78.9) | not run |
| C | 16.7 (13.8–19.4) | 36.9 (32.0–41.7) | 35.1 (30.9–39.1) | **85.4** (82.4–88.2) | not run |
| M | **30.7** (27.4–34.0) | 45.4 (40.6–50.3) | 46.7 (42.4–51.1) | **84.4** (81.3–87.2) | not run |
| L | 22.3 (18.7–25.8) | 42.1 (37.5–46.5) | 43.1 (38.7–47.5) | 84.3 (81.0–87.3) | **87.7** (84.8–90.3) |

Per seed, no text: A 32.0, 31.3, 31.7; M 31.0, 30.0, 31.2; L 22.8, 22.2, 22.0; C 16.5, 16.5, 17.0. Native: M 84.3, 84.2, 84.6; L 87.8, 88.3, 87.0. Seed spread is under one point for every new cell except goal for M (44.1–47.2).

## 2. Missing context

### Half exposure removes the deficit (M)

| Contrast | Result |
|---|---|
| M minus A, no text | −1.0 (−2.6 to 0.5); per seed −1.0, −1.3, −0.6 |
| C minus A, no text | −15.0 (−19.2 to −11.0) |
| Share of C's deficit that M retains | 0.06 (−0.04 to 0.16) |
| M minus C, with the instruction (cost of mixing) | −1.0 (−2.3 to 0.3) |
| M with `Instruction: none` (a form it never saw) | 28.7 (25.3–32.3); −2.0 against its deleted-field score (−4.2 to 0.4); C scores 11.2 on the same prompt |

By action, M's gap to A with no text is within noise for every action type (clicks −0.3, scrolls −3.9, wait +0.6), where C's was −19.0 on clicks and −52.3 on scrolls.

So M is not between the 0% and 100% models. It sits at the 0% end without the instruction and at the 100% end with it.

### But only for the conditions it was trained on

| Contrast | Result |
|---|---|
| M minus A, goal given | −4.5 (−8.6 to −0.9) |
| M minus A, goal + history given | −2.3 (−5.1 to 0.6) |
| M minus B, goal + history given | −15.5 (−18.8 to −12.3) |

With a goal in the prompt, M answers "wait" on 13.6% of non-wait steps; A does so on 0.8%.

### The usual low-level setting creates the same dependency (L)

| L when … | Accuracy | Change from its native 87.7 |
|---|---|---|
| step instruction deleted (goal + history remain) | 43.1 | −44.6 (−49.1 to −40.0) |
| step instruction set to `none` | 36.1 | −51.5 (−55.9 to −47.1) |
| goal and history deleted (step instruction remains) | 84.3 | −3.4 (−5.1 to −1.8) |
| goal and history set to `none` | 84.9 | −2.8 (−4.6 to −1.0) |
| everything deleted | 22.3 | −65.4 |

| Contrast on identical prompts | Result |
|---|---|
| L minus B, goal + history given | −19.1 (−22.7 to −15.3) |
| L minus A, goal + history given | −5.8 (−9.1 to −2.4) |
| L minus A, no text | −9.4 (−14.0 to −5.3) |
| L minus C, no text | +5.7 (3.4 to 8.0) |
| L native minus C native | +2.3 (0.9 to 3.7) |

L was trained with goal and history in every example, yet given only those it scores below a model that never saw any text. By action, against B on goal + history: clicks −25.9, scrolls −22.1, back −51.7, and "wait" +27.4. L answers "wait" on 31.6% of non-wait steps with goal + history alone and on 51.2% when the instruction is `none`.

L barely uses its goal and history when the step instruction is present: removing them costs 3.4 points.

## 3. Capability profile

No deployment mix of inputs is known, so I report a profile and not one score.

**Regret** for an input is the best accuracy any of the five models reaches on that input minus this model's accuracy. Normalising by the best model per input removes what no model can know without the text and leaves what this model's training cost it. The best model is re-chosen inside every bootstrap draw. The four inputs every model was tested on are weighted equally; a second weighting that doubles each model's own training input is shown to check that the ranking does not depend on the choice.

| Model | Native | Mean of four inputs | Worst of four | Mean regret | Worst regret | Mean regret, own input doubled |
|---|---|---|---|---|---|---|
| A | 31.7 | 51.4 (48.5–54.4) | 31.7 | 6.2 (4.9–8.0) | 13.2 (10.4–16.3) | 4.9 |
| B | 62.2 | 54.8 (51.6–58.1) | 30.6 | 2.8 (2.1–4.0) | 10.0 (7.7–12.4) | 2.2 |
| C | 85.4 | 43.5 (40.8–46.2) | 16.7 | 14.1 (11.2–17.4) | 27.1 (22.5–32.2) | 11.3 |
| M | 84.4 | 51.8 (48.9–54.8) | 30.7 | 5.8 (4.3–7.7) | 15.5 (12.3–18.8) | 4.8 |
| L | 87.7 | 47.9 (45.5–50.5) | 22.3 | 9.6 (7.5–12.1) | 19.1 (15.3–22.7) | 9.6 |

Regret by input:

| Model | No text | Goal | Goal + history | Step instruction |
|---|---|---|---|---|
| A | 0.0 | 1.1 | 13.2 | 10.3 |
| B | 1.1 | 0.0 | 0.0 | 10.0 |
| C | 15.0 | 14.2 | 27.1 | 0.0 |
| M | 1.0 | 5.7 | 15.5 | 1.0 |
| L | 9.4 | 8.9 | 19.1 | 1.2 |

- The two models with the highest native accuracy (L and C) have the two worst profiles. Richer training input bought native-condition performance, not capability across conditions.
- The best profile belongs to B, the plainest text condition.
- M is within about a point of the best model on both inputs it trained on, and 6 and 16 points behind on the two it did not.
- No model is within 10 points of the best on all four inputs.
- Worst-case accuracy is "no text" for every model, which mostly reflects missing information; worst regret is the more useful column.

Recovery when another source is supplied (accuracy with it minus accuracy with no text): the goal adds 14.7 to 20.4 points for every model, including A, which never trained on text.

## 4. Format shift

Run this morning on B and C (`format_shift_results.md`): renaming, reordering or relabelling a field with its content intact costs C 0.0–0.4 points and B 0.1–3.1; removing the content costs 74.2 and 35.5.

New today, bearing on the same question: M handles an absence written in a form it never saw (`Instruction: none`, 28.7) almost as well as the form it trained on (30.7), while C does not (11.2). For L, writing `none` for the step instruction costs 7.0 points more than deleting it (−8.7 to −5.1); writing `none` for goal and history makes no difference (+0.7).

## 5. Wrong step instruction

The instruction of a step from another episode, always with a different action type from the true one (the frozen mismatched pairing).

| Model, prompt | Follows the wrong action type | Still the true action | Answers "wait" | Another action |
|---|---|---|---|---|
| A, wrong instruction alone | 61.4 (52.3–69.8) | 9.6 | 4.0 | 13.8 |
| C, wrong instruction alone | 64.3 (55.5–72.3) | 6.6 | 35.9 | 7.0 |
| M, wrong instruction alone | 62.7 (53.7–70.7) | 6.7 | 28.9 | 10.5 |
| L, wrong instruction alone | 70.6 (62.6–77.7) | 6.0 | 15.9 | 8.2 |
| **L, wrong instruction with the true goal and history** | **57.2** (48.2–66.1) | **11.4** (7.6–16.3) | 36.7 | 6.9 |

Per seed, follows the wrong type: M 64.8, 59.7, 63.6; L alone 71.0, 69.6, 71.2; L with goal and history 58.4, 56.4, 56.8.

Split by what the wrong instruction asks for:

| | Wrong instruction asks for a click (181 steps; its target is not on this screen) | | Wrong instruction can be done on any screen (509 steps) | |
|---|---|---|---|---|
| Model | clicks anyway | answers "wait" | carries out the full wrong action | answers "wait" |
| A | 68.1 | 10.5 | 46.5 | 1.6 |
| C | 20.8 | 72.9 | 75.7 | 22.7 |
| M | 29.3 | 59.1 | 70.4 | 18.1 |
| L, alone | 65.0 | 29.8 | 67.5 | 10.9 |
| L, with true goal and history | 26.5 | 57.5 | 63.6 | 29.3 |

When a model takes the wrong instruction's action type and the action has an argument (scroll direction, typed text, app name), it reproduces the argument 74% of the time (A) and 90–92% (C, M, L).

Paired differences:

| Contrast | Follows wrong type | "Wait" to wrong clicks | Full wrong action, any-screen |
|---|---|---|---|
| M minus C | −1.6 (−4.6 to 1.1) | −13.8 (−22.4 to −6.9) | −5.3 (−9.1 to −2.4) |
| M minus A | +1.3 (−5.7 to 8.7) | +48.6 (37.4 to 59.4) | +23.9 (16.0 to 32.6) |
| L with true goal and history minus L without | −13.4 (−20.6 to −7.0) | +27.6 (15.7 to 39.3) | −3.9 (−10.9 to 2.6) |

### Does a correct goal and history protect L?

Restricted to the 246 steps that L gets right from goal + history alone (in at least two of three seeds) and whose true action is not "wait":

| Wrong instruction | Steps | Keeps the true action | Follows the wrong type | Carries out the full wrong action | Answers "wait" |
|---|---|---|---|---|---|
| any | 246 | 11.5 (5.9–18.7) | 57.3 (45.5–68.6) | 45.5 | 28.9 (19.7–39.2) |
| asks for a click | 76 | 25.9 (11.6–42.5) | 32.0 | – | 36.0 |
| can be done on any screen (not "wait") | 128 | 3.4 (0.0–9.8) | 74.2 (58.4–86.9) | 70.6 (54.3–84.4) | 17.2 |

On the same 246 steps with the goal and history removed, L keeps the true action in 1.2% and follows the wrong type in 71.4%.

So on steps where L demonstrably can find the right action from goal and history, the right action survives a wrong step instruction in only 11.5% of cases. The correct goal and history lower instruction-following by about 14 points, and most of that goes to "wait", not to the right action.

### When does each model answer "wait"?

Share of the 634 steps whose true action is not "wait":

| Prompt | A | B | C | M | L |
|---|---|---|---|---|---|
| true step instruction | 0.2 | 0.2 | 1.5 | 1.2 | 1.3 |
| no text | 1.8 | 3.3 | 59.6 | 1.7 | 19.7 |
| instruction set to `none` | – | – | 90.0 | 17.0 | 51.2 |
| goal only | 0.8 | 0.6 | 39.0 | 13.6 | 18.0 |
| goal + history | 2.4 | 3.0 | 47.5 | 18.5 | 31.6 |
| wrong click instruction | 1.6 | – | 68.0 | 54.3 | 48.0 |
| wrong instruction of another kind | 0.6 | – | 9.0 | 4.8 | 19.4 |

(For L the wrong-instruction columns are with the true goal and history present.)

In C, "wait" follows both a missing instruction and one that does not fit the screen. In M the two come apart: almost never for a missing instruction it was trained to do without (1.7%), often for an instruction whose target is absent (54.3%). That is a response to an instruction that does not fit the screen, and it is selective: it is rare for a true instruction (1.2%) and rare for a wrong instruction that can be carried out anywhere (4.8%). It is not a check against the goal: L executes a wrong any-screen instruction 71% of the time with the correct goal in view.

## 6. Context substitution and redundancy

Pre-registered before any new checkpoint existed (`h4_preregistration.md`). Outcome: accuracy on click steps when the goal is given in place of the step instruction.

| Test | A (control) | B | C | M | L |
|---|---|---|---|---|---|
| T-click-R2: high minus low instruction–goal overlap (145 against 268 clicks) | 2.8 (−7.0 to 12.8) | 14.0 (4.8 to 23.5) | 21.4 (12.5 to 30.5) | **9.8 (0.0 to 19.7)** | **18.3 (9.5 to 27.2)** |
| T-click-R3: goal + history predicts the action type, yes minus no (236 against 184) | 8.2 (−1.3 to 17.7) | 15.8 (4.8 to 26.4) | 9.4 (−2.8 to 19.8) | 11.8 (1.7 to 21.2) | 8.3 (−0.6 to 17.7) |
| T-all-R3: all steps, stratified by action type | 9.8 (1.0 to 20.0) | 14.4 (5.8 to 24.7) | 8.4 (−0.5 to 17.0) | 11.4 (3.7 to 19.8) | 7.4 (0.3 to 15.1) |

**Verdict under the rule fixed in advance** (at least 10 points with an interval excluding zero, in both M and L): the primary test is met for L and narrowly missed for M (9.8, interval touching zero). T-click-R3 is met for M and missed for L. **H4 is not established by the pre-registered tests.**

R1 (the typed text or app name is in the goal) cannot be tested here: 7 validation steps lack it. Descriptively, with the goal given, M scores 74.4 on the 91 steps that have it and 28.6 on the 7 that do not.

**Post hoc, not pre-registered.** The level comparison was confounded in a way I did not anticipate: high-overlap clicks are much harder without any text (A: 19.3 against 39.2). Comparing the *gain* from adding the goal removes that:

| Gain from the goal on clicks (goal minus no text) | A | B | C | M | L |
|---|---|---|---|---|---|
| high overlap | 30.3 | 36.8 | 36.3 | 31.0 | 34.7 |
| low overlap | 7.7 | 7.5 | 8.7 | −0.4 | 8.1 |
| difference | 22.6 (13.9 to 31.7) | 29.3 (17.6 to 41.1) | 27.6 (17.2 to 38.2) | 31.4 (21.4 to 41.8) | 26.6 (17.8 to 35.8) |

All five models, including the one never trained on text, gain 23–31 points more from the goal where it shares words with the instruction. That fits "substitution follows redundancy, and it is a property of the information, not of training". It was found after looking and needs a pre-registered replication; GUIOdyssey is the place for it.

## 7. Limits

- One dataset, one 3B model, 690 steps; rare actions have 29–56 examples.
- 2,000 updates on 4,000 steps; not converged.
- A, B, C and M were not evaluated with all three fields, so the regret profile covers four inputs, not five.
- B has no mismatched wrong-instruction cell (only the random pairing from the earlier run), so it is absent from section 5.
- The wrong instructions come from other episodes. Near-miss conflicts (an instruction for a different element on the same screen) are untested.
