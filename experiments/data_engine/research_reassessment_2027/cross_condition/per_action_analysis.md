# Per-action analysis

690 validation steps, mean of three seeds per checkpoint. Intervals are 95% episode bootstraps of the seed-averaged score. "back" has 29 steps and "long_press" has 1; they are shown where useful but not interpreted. Full numbers: `cross_condition_results.json` (`per_action`, `per_action_contrasts`, `recovery`). Figure: `cross_condition_visualizations/3_per_action_change.png`.

## Step accuracy by action type and input

Native cells are in bold. Read across a row to see what one action needs; do not rank cells of different kinds against each other.

**A, trained on screenshot only**

| Action (n) | Screenshot only | + goal (OOD) | + goal + history (OOD) | + step instruction (OOD) | Wrong screenshot |
|---|---|---|---|---|---|
| click (420) | **33.1** | 48.7 | 43.6 | 79.4 | 5.6 |
| scroll (86) | **52.3** | 53.9 | 57.0 | 55.0 | 23.3 |
| wait (56) | **47.6** | 42.9 | 50.0 | 31.0 | 1.8 |
| type (53) | **9.4** | 72.3 | 75.5 | 90.6 | 0.0 |
| open_app (45) | **3.0** | 65.2 | 72.6 | 93.3 | 0.0 |
| back (29) | **5.7** | 8.0 | 17.2 | 100.0 | 4.6 |

**B, trained on goal + history**

| Action (n) | Goal + history | History → `none` | History field deleted | Goal → `none`, history kept | Both → `none` | Both fields deleted | Step instruction (OOD) | Wrong screenshot |
|---|---|---|---|---|---|---|---|---|
| click (420) | **55.6** | 37.3 | 51.4 | 31.3 | 23.3 | 33.8 | 82.5 | 4.9 |
| scroll (86) | **70.5** | 24.8 | 43.8 | 63.2 | 48.1 | 39.1 | 60.9 | 43.4 |
| wait (56) | **66.1** | 18.5 | 37.5 | 66.7 | 52.4 | 51.8 | 21.4 | 25.0 |
| type (53) | **81.8** | 25.2 | 69.2 | 6.9 | 6.9 | 7.5 | 91.2 | 5.7 |
| open_app (45) | **80.7** | 80.7 | 46.7 | 0.7 | 0.7 | 0.7 | 69.6 | 79.3 |
| back (29) | **62.1** | 70.1 | 69.0 | 44.8 | 40.2 | 8.0 | 100.0 | 46.0 |

**C, trained on step instruction**

| Action (n) | Step instruction | Instruction → `none` | Instruction field deleted | Goal | Goal + history | Goal in instruction slot | Wrong screenshot |
|---|---|---|---|---|---|---|---|
| click (420) | **83.7** | 4.6 | 14.1 | 32.5 | 26.1 | 31.7 | 7.9 |
| scroll (86) | **87.6** | 0.0 | 0.0 | 7.4 | 3.9 | 8.5 | 86.4 |
| wait (56) | **72.0** | 97.0 | 90.5 | 82.7 | 97.0 | 82.7 | 61.3 |
| type (53) | **97.5** | 6.9 | 9.4 | 75.5 | 83.6 | 73.0 | 49.7 |
| open_app (45) | **89.6** | 0.0 | 0.0 | 56.3 | 67.4 | 59.3 | 90.4 |
| back (29) | **100.0** | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 100.0 |

## Which actions depend most on language

Paired loss within a checkpoint when its text is removed (marker version), with intervals:

| Action | C loses its instruction | B loses goal and history |
|---|---|---|
| click | −79.1 (75.2 to 83.0) | −32.3 (27.0 to 37.5) |
| scroll | −87.6 (72.4 to 97.5) | −22.5 (9.4 to 32.7) |
| wait | **+25.0** (15.3 to 36.3) | −13.7 (2.2 to 26.7) |
| type | −90.6 (82.7 to 96.4) | −74.8 (63.6 to 84.6) |
| open_app | −89.6 (80.0 to 97.8) | −80.0 (68.9 to 90.4) |

- **Typing and app opening cannot be done without text by any model**: 0–9% in every no-text cell, for all three training conditions. The argument (what to type, which app) is only in the text.
- **Clicking and scrolling split by training.** The screenshot-only model clicks correctly 33% of the time and scrolls correctly 52% with no text. The step-instruction model manages 5% and 0%: it has no fallback.
- **"wait" goes the other way.** Without an instruction, model C answers "wait" on 90% of steps, so it gets 97% of the wait steps and almost nothing else. Its 11.2% overall accuracy without an instruction is nearly all this default.

## Which actions the screenshot is needed for

The wrong-screenshot control shows what each model can do from text alone. Model C keeps scroll (86), open_app (90), back (100) and half of typing (50), and loses clicking (84 → 8). So for the step-instruction model the screen is needed for pointing and little else. Model A with the wrong screenshot drops to 6.6% overall: the same as always clicking the screen's median point (6.2%), although its mix of predicted action types is unchanged. Its 31.7% therefore comes from reading the screen, not from action-type frequencies.

## Which actions benefit from history

Model B, own history versus history removed, two removal methods:

| Action | History → `none` | History field deleted |
|---|---|---|
| click | −18.3 (12.8 to 23.9) | −4.2 (0.9 to 7.5) |
| scroll | −45.7 (22.2 to 62.4) | −26.7 (12.7 to 41.1) |
| wait | −47.6 (34.6 to 60.4) | −28.6 (16.7 to 42.0) |
| type | −56.6 (44.9 to 67.3) | −12.6 (4.9 to 21.4) |
| open_app | 0.0 | −34.1 (21.5 to 47.4) |

- By either method, **scroll and wait gain most from history** (27–29 points with the field deleted). These are the actions that repeat: the previous action is often the same as the next.
- The two methods disagree sharply elsewhere, and the reason is visible in the predictions. `Previous actions: none` is what model B saw on the first step of every training episode. Given it on a later step, B predicts open_app 32% of the time (true rate on later steps: 0%). With the field deleted it predicts open_app 1.5% of the time.
- The same cue explains open_app: B opens the right app 81% of the time when it sees `Previous actions: none`, and 47% when the field is absent. It uses the empty-history marker to recognise the start of a task.
- With goal removed and history kept, typing and app opening are at 7% and 1%: history cannot replace the goal for these.

## Substitution: goal + history in place of a step instruction (model C)

Recovery = (accuracy with the substitute − accuracy with no instruction) / (accuracy with the instruction − accuracy with no instruction).

| Action (n) | No instruction | Goal + history | Step instruction | Recovery (95% interval) |
|---|---|---|---|---|
| all (690) | 11.2 | 35.1 | 85.4 | 32% (27 to 37) |
| type (53) | 6.9 | 83.6 | 97.5 | 85% (75 to 93) |
| open_app (45) | 0.0 | 67.4 | 89.6 | 75% (62 to 87) |
| click (420) | 4.6 | 26.1 | 83.7 | 27% (22 to 32) |
| scroll (86) | 0.0 | 3.9 | 87.6 | 4% (1 to 10) |
| back (29) | 0.0 | 0.0 | 100.0 | 0% (not interpreted) |

"wait" is left out: the model already gets 97% of wait steps with no instruction, so the ratio is undefined.

The pattern matches what the text contains. The goal names the typed string in 52 of 53 typing steps and the app in 39 of 45 app-opening steps, so those recover. Nothing in a goal says "scroll now" or "go back". For model C, history adds nothing on top of the goal (35.1 with history, 36.9 without; difference −1.8, −4.4 to 0.6), and placing the goal after `Instruction:` instead of `Goal:` makes no difference (−0.3, −1.2 to 0.5).

## What training on step instructions adds beyond having the instruction at inference

All three models given the step instruction:

| Action | A (never trained on it) | B (never trained on it) | C (trained on it) |
|---|---|---|---|
| click | 79.4 | 82.5 | 83.7 |
| type | 90.6 | 91.2 | 97.5 |
| open_app | 93.3 | 69.6 | 89.6 |
| scroll | 55.0 | 60.9 | 87.6 |
| wait | 31.0 | 21.4 | 72.0 |
| back | 100.0 | 100.0 | 100.0 |

Models that never saw a step instruction in fine-tuning use it almost as well as model C for click, type, back and (for A) open_app. The 10-point overall gap comes from scroll and wait. For scroll, A and B pick the right action type 97% of the time and the wrong direction about 40% of the time: the mapping from the instruction's wording to the dataset's direction convention is something only C was trained on. For wait, the step instruction on a wait step usually describes the previous action, and only C has learned that.
