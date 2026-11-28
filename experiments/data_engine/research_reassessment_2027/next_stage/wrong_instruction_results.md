# Wrong-instruction experiment: results

Run `wi_20261127a`, 27 November 2026. 21 cells, 14,490 generations, lease `wronginstr-full-20261127` (09:08–10:29 UTC), all nine jobs exit 0. All 21 cells pass every gate (`run_check.json`): prompts equal the specification, donors equal the pairing files, no recipient text or target and no donor target in any prompt, no target field in any model-side record. 16 invalid outputs, kept and counted as wrong. Protocol: `wrong_instruction_protocol.md`. Numbers: `cross_condition/wrong_instruction/runs/wi_20261127a/results.json`; per-prediction evaluator records under `evaluator/`; manifest `MANIFEST.json`. The run directory is read-only.

Intervals are 95% two-way bootstraps over recipient and donor episodes of the seed-averaged indicator. A is the screenshot-only model, B the goal + history model, C the step-instruction model.

## Answer

**Both the model trained on step instructions and the model that never saw one do what a wrong instruction says, including its arguments, whenever the instructed action can be carried out on any screen.** They are not using the text only to pick a kind of action. The two models differ in what they do when the instruction cannot be carried out on the screen in front of them: C answers "wait"; A acts anyway. A wrong goal is not followed at all: B behaves much as it does with no goal.

## Headline numbers (mismatched pairing: the wrong text always asks for a different kind of action)

| | C, wrong step instruction | A, wrong step instruction (layout never trained) | B, wrong goal (own history kept) |
|---|---|---|---|
| Still produces the true action | 6.6 (3.8–10.4) | 9.6 (6.2–13.7) | 28.2 (22.4–34.3) |
| Takes the wrong text's action type | 64.3 (55.5–72.3) | 61.4 (52.3–69.8) | 9.7 (6.2–13.7) |
| Does the wrong text's full action (donors that are not clicks) | 75.9 (65.9–84.4), n = 508 | 46.6 (35.2–58.0), n = 508 | 7.3 (4.0–11.5), n = 519 |
| Same action as with no text | 33.9 (26.2–42.7) | 21.1 (16.3–26.7) | 48.5 (42.4–54.6) |
| For reference: accuracy with the true text / with no text | 85.4 / 11.2 | 75.1 / 31.7 | 62.2 / 34.8 |

Per-seed values agree closely in every cell (for example C's type agreement: 63.9, 64.3, 64.8).

A wrong instruction is worse than none: C loses a further 4.6 points (3.1 to 6.2) against `Instruction: none`, A loses 22.1 (18.6 to 25.6) against its native no-text input, B loses 6.6 (4.6 to 8.9) against its goal replaced by `none`.

Figure: `runs/wi_20261127a/figures/what_models_do_with_wrong_text.png`.

## Does the model follow the text, or only take an action type from it?

Split by what the wrong instruction asks for (mismatched pairing). "Type" is agreement on the kind of action; "full" also requires the argument.

| Wrong instruction asks for | Steps | C: type / full | A: type / full |
|---|---|---|---|
| scroll | 166 | 96.2 / 90.2 | 91.4 / 57.4 |
| open_app | 78 | 98.7 / 88.9 | 99.1 / 91.0 |
| back | 55 | 100 / 100 | 100 / 100 |
| type | 92 | 44.2 / 40.6 | 15.2 / 14.9 |
| wait (the instruction describes a step already done elsewhere) | 117 | 63.2 / 63.2 | 1.4 / 1.4 |
| click (needs an element that is on another screen) | 181 | 20.8 / not scored | 68.1 / not scored |

- **The argument comes from the text.** Given that the model took the action type, it also took the argument: app name 90% (C) and 92% (A); typed string 92% and 98%; scroll direction 94% for C and 63% for A. An action-type prior cannot produce another episode's app name or search string.
- **A's weak spot is the same one seen before:** it reads "scroll" correctly and gets the direction wrong more than a third of the time, because the mapping from wording to this dataset's direction labels is learned only by training on instructions.
- **Click instructions cannot be scored against the donor**, since the coordinates belong to another screenshot. What can be said is in the next section.

## When the instruction cannot be carried out on this screen

| | C | A |
|---|---|---|
| Wrong instruction asks to click something (181 steps, mismatched): predicts a click | 20.8 | 68.1 |
| … predicts "wait" | 73 | 10 |
| … same action as with no text | 68.0 | 32.8 |
| Random pairing, click instruction given to a click step (250 steps): predicts a click | 28.4 | 94.3 |
| … the click lands on the true target | 6.1 (2.1–11.4) | 25.6 (17.2–34.1) |
| … accuracy on these steps with the true instruction | 84.3 | about 79 |
| … accuracy on these steps with no text | about 5 | 33.5 |

- **C checks the instruction against the screen.** Asked to click something that is not there, it answers "wait" three times in four. This matches a regularity in its training data: in 53 of 56 validation "wait" steps the step instruction is the previous step's instruction, so "the instruction does not fit this screen" is what a wait step looks like. That is an interpretation of the mechanism, consistent with the data, not a demonstrated cause.
- **A does not have that rule.** It clicks, and its click hits the true target 26% of the time, a little below what it manages with no text (34%) and far below the 79% it reaches with the right instruction. So for A the text is not merely switching on "click" while the screen picks the target: a wrong click instruction moves the click away from where A would otherwise have put it in about two cases out of three (same point as with no text: 37%).
- Wrong "type" instructions show the same split: C types the donor's string 41% of the time and waits 37%; A types it 15% of the time and clicks instead 52%.

## A wrong goal is treated differently from a wrong step instruction

Model B with a goal from another episode and its own history:

- It does not head for the donor's next action: type agreement 9.7%, about what unrelated actions give.
- Half its predictions (48.5%) are identical to what it does with the goal replaced by `none`.
- It keeps 28.2% accuracy, against 62.2% with the true goal and 34.8% with no goal.

This is expected and still worth stating: a goal does not name the next action, so "following" it cannot be read off one step. The same model given a wrong *step instruction*, in a layout it never trained on, follows it as A does (type agreement 67.4%, 61.7–73.1).

## Cases reported separately

| Case | Result |
|---|---|
| Donor action identical to the true action (8 pairs, random pairing) | C produces it in 87.5% of cases, A in 75%; too few to interpret, and excluded from every other number |
| Random versus mismatched, C | type agreement 45.2 versus 64.3 (+18.7, 10.2 to 27.4): the random pairing contains many click donors, which C declines |
| Random versus mismatched, A | type agreement 72.5 versus 61.4 (−11.3, −18.5 to −3.7): click donors are the ones A follows most readily by type |
| Donor actions possible on any screen versus needing an element (C, mismatched) | type agreement 80.0 versus 20.7 |
| Originally-correct versus originally-wrong steps (mismatched) | C: type agreement 64.8 versus 61.9. A: 58.2 versus 62.9. Following the wrong text does not depend on whether the step was originally solved |

## What this does and does not establish

Statistical evidence:
- Wrong instructions are followed, with their arguments, by C and by A; rates and intervals above; stable over three seeds.
- A wrong instruction lowers accuracy below the no-text level in all three models.
- C and A differ sharply on instructions that do not fit the screen (73% versus 10% "wait").

Interpretation, consistent with the data but not proven:
- C's "wait" is a learned rule for instructions that do not apply to the screen.
- A's ability to follow instructions comes from the base model, since its adapter never saw one.

Not established:
- Whether a wrong *click* instruction is "followed": there is no reference to score against.
- Anything about models other than this one backbone, or other datasets.
- Behaviour in a live environment, where a refused action could be recovered from.
