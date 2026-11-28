# Statistical analysis

27 November 2026. Covers the AndroidControl matrix (9 checkpoints, 690 validation steps, 137 episodes) and the wrong-instruction run. No GUIOdyssey model has been trained, so nothing here is cross-dataset. Sources: `cross_condition/cross_condition_results.json`, `cross_condition/supplement_results.json`, `decomposition.json` (this directory), `cross_condition/wrong_instruction/runs/wi_20261127a/results.json`.

## How every number is computed

- **Seeds.** Three per training condition. Per-step scores are averaged over seeds first. Seeds are never counted as extra evaluation episodes. Per-seed values and their spread are reported next to each mean.
- **Intervals.** 95% bootstrap over episodes of the seed-averaged score, 4,000 draws; differences are paired on the same steps. For wrong-instruction cells the bootstrap resamples recipient episodes and donor episodes independently, because one donor can serve several recipients.
- **Invalid outputs** are in every denominator as wrong.
- **Kinds of cell are kept apart:** native, removal, substitution, out-of-distribution, wrong-context. They are never ranked against each other.
- **Subsets.** Originally-correct and originally-wrong steps are defined per checkpoint and reported beside the full sample, which stays primary.
- **Small classes.** "back" has 29 validation steps and "long_press" 1; they are shown but not interpreted.

## Two kinds of contrast that answer different questions

| Contrast | What it estimates | What it cannot show |
|---|---|---|
| Same checkpoint, different input | What that information is worth to that model at inference | Whether the task needs it: a model can fail only because it was never trained to cope |
| Same input, different training | What training changed, with the prompt text identical for both models | Why: lost capability, or a response to an unfamiliar prompt layout |

Because the three conditions were trained with the same data, order, budget and seeds, the second contrast is a comparison between randomised-by-seed treatments and supports a causal reading for *this* backbone, dataset and budget. It does not separate dependency from layout shift; see "Not separated" below.

## Is dependency learned or inherent? (Scientific question 1)

Step accuracy, mean of three seeds, with paired differences and intervals.

| Action (steps) | Best any model does with no text | A given the step instruction, gain over no text | No text: C minus A (same prompt) | Step instruction: C minus A (same prompt) |
|---|---|---|---|---|
| all (690) | 31.7 | +43.4 (39.4 to 47.8) | −15.0 (−19.2 to −11.0) | +10.3 (7.7 to 12.9) |
| click (420) | 33.8 | +46.3 (41.8 to 51.3) | −19.0 (−22.9 to −15.0) | +4.3 (1.7 to 6.9) |
| scroll (86) | 52.3 | +2.7 (−11.6 to 13.6) | −52.3 (−67.0 to −33.8) | +32.6 (21.2 to 47.8) |
| wait (56) | 90.5 (a default, see text) | −16.7 (−24.4 to −9.2) | +42.9 (30.1 to 56.7) | +41.1 (28.9 to 53.1) |
| type (53) | 9.4 | +81.1 (70.0 to 90.7) | 0.0 (−3.8 to 3.8) | +6.9 (0.6 to 14.7) |
| open_app (45) | 3.0 | +90.4 (81.5 to 97.8) | −3.0 (−8.1 to 0.0) | −3.7 (−11.1 to 3.7) |

Reading the four sources of dependence the directive asks to separate:

1. **Needed by the task.** Typing and app opening: no model exceeds 9% without text, and training makes no difference (C minus A is zero). The argument exists only in the text (typed string in the instruction for 53 of 53 steps, app name for 41 of 45). This dependence is in the task, not in any model.
2. **Available redundantly.** The goal carries the typed string in 52 of 53 steps and the app name in 39 of 45, and carries no word for scroll, back or wait in any step. Substitution of goal + history for the step instruction recovers 85% and 75% of the loss for the first two and 4% and 0% for scroll and back. Redundancy in the data predicts where substitution works.
3. **Introduced by training.** Clicking and scrolling without text: the screenshot-only model reaches 33% and 52%; the step-instruction model, on the identical prompt, reaches 14% and 0%. That 19- and 52-point deficit exists only because of how C was trained. The goal + history model shows no such deficit (overall −1.1, −4.5 to 2.2).
4. **Inferred from pre-training.** The screenshot-only adapter never saw an instruction and gains 43 points from one; it follows a *wrong* instruction's app name 92% and typed string 98% of the time when it takes that action type. Fine-tuning on instructions adds 10 points on top, concentrated in scroll direction and wait.

The "wait" row is a caution against reading accuracy as capability. C scores 90% on wait steps with no text because it answers "wait" to almost everything; "wait" is 6.5% of training labels, so this is not a frequency prior.

**Causality.** The action-type pattern alone would be a correlation. The causal support comes from the interventions: removing or replacing text within a checkpoint; swapping the screenshot; supplying a wrong instruction; and comparing matched training conditions on an identical prompt.

## Capability versus conditional performance

Summary over the four canonical inputs, in the style used by earlier missing-modality studies (average and worst case):

| Trained on | Native | Average over the four inputs | Worst case | With no text | Share of native accuracy kept with no text |
|---|---|---|---|---|---|
| A screenshot | 31.7 | 51.4 | 31.7 | 31.7 | 100% |
| B goal + history | 62.2 | 54.8 | 30.6 | 30.6 | 49% |
| C step instruction | 85.4 | 43.5 | 16.7 | 16.7 | 20% |

The ordering by native accuracy (C > B > A) is the reverse of the ordering by worst case (A ≥ B > C). Higher native accuracy did not mean a more adaptable model. Whether a model that "never had" the context is beaten: B is level with A (−1.1, −4.5 to 2.2); C is below it (−15.0, −19.2 to −11.0).

Across the 3 × 4 matrix the inference input accounts for 86% of the variance in accuracy, the training condition 5%, their interaction 9%. This is a description of twelve cell means, not a significance test.

## Instructions followed, or used as an action prior? (Scientific question 2)

From the wrong-instruction run, mismatched pairing (`wrong_instruction_results.md`):

| Evidence | C | A |
|---|---|---|
| Takes the wrong text's action type | 64.3 (55.5–72.3) | 61.4 (52.3–69.8) |
| Full wrong action, donors that are not clicks | 75.9 (65.9–84.4) | 46.6 (35.2–58.0) |
| Argument taken, given the type: app name / typed string / scroll direction | 90 / 92 / 94 | 92 / 98 / 63 |
| Wrong click instruction: answers "wait" | 73 | 10 |
| True action still produced | 6.6 (3.8–10.4) | 9.6 (6.2–13.7) |

An action-type prior cannot supply another episode's app name or search string, so the text is followed for content. Clicks cannot be scored against the donor; the indirect evidence is that a wrong click instruction lowers A's hit rate on the true target from 34% (no text) to 26%, against 79% with the right instruction.

## Stability

- Every primary, substitution and wrong-context result has the same sign in all three seeds. Seed standard deviation is at most 2.7 points for within-checkpoint removal and 4.7 for out-of-distribution cells; episode intervals are ±3 to ±5.
- Episode-level effects are no more variable than the mix of steps explains (permutation p from 0.11 to 0.89).

## Not separated by anything done so far

- **Dependency versus layout shift.** When C is given "Choose the next action." alone, it sees less information *and* a prompt layout it never trained on. Two partial checks exist: `Instruction: none` (trained layout, no content) gives 11.2 against 16.7 for the deleted field, and moving the goal between the `Goal:` and `Instruction:` slots changes nothing (−0.3). Neither is the needed control: a training-time ablation (train and test without the field) is model A, but a format-only change with information intact has not been run.
- **Budget.** All checkpoints are from 2,000 updates and were still improving.
- **Backbone and dataset.** One of each.

## Grading of the claims

| Claim | Grade |
|---|---|
| C falls below A when both get no text; B does not | Statistical evidence, three seeds, paired |
| A uses an instruction it never trained on | Statistical evidence |
| Wrong instructions are followed with their arguments by C and A | Statistical evidence |
| C answers "wait" when an instruction does not fit the screen because wait steps looked like that in training | Mechanistic interpretation; consistent with the data regularity, not tested by intervention |
| A's instruction-following is inherited from pre-training | Interpretation; follows from its training input, but the base model alone cannot be scored (it rarely emits valid actions) |
| Dependency grows with how completely the context determines the answer | Hypothesis; two data points (B and C) |
| Any of this holds for other backbones, datasets or live use | Speculation until tested |
