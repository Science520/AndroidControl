# Data integrity report

Run on 26 November 2026 on CPU (`audit_phase0.py` → `audit_phase0.json`). **All prerequisites pass**, with two observations that affect interpretation.

## Files

| File | Rows | Episodes | Split | Hash matches manifest |
|---|---|---|---|---|
| `lora/data/eval_validation.jsonl` | 690 | 137 | official validation | yes |
| `lora/data/eval_probe_labelled.jsonl` | 600 | 600 | train (held out from LoRA training) | yes |
| `lora/data/train_subset.jsonl` | 4,000 | 3,297 | train | yes |

The data manifest hash (`5b91517a…`) is the one recorded in all nine training configs. The source record file matches the hash recorded when the data were built.

## Checks

| Check | Result |
|---|---|
| Validation and probe screenshots exist and their bytes match the recorded hash | 1,290 of 1,290 |
| Training episodes shared with validation | 0 |
| Training screenshots shared with validation | 0 |
| Training episodes shared with the probe-labelled set | 0 |
| Probe-labelled episodes shared with validation | 0 |
| Target action equals the source action | 1,290 of 1,290 |
| Goal and step instruction equal the source text | 1,290 of 1,290 |
| History equals the targets of the up-to-three immediately preceding steps of the same episode | 1,290 of 1,290 |
| History containing the current or a later step | 0 |
| Episodes with missing steps (which would make "previous" ambiguous) | 0 |
| Test split read by the builder, the training runs or this audit | no |

The target is one field per row and is the same object whatever the input condition, so every cell of the matrix is scored against the identical action.

Evaluator-only fields: the `probe_cell` label exists only in the probe-labelled file and is never placed in a prompt. Prompts are built by functions that receive only the fields their condition allows (goal, history, step instruction), so the target cannot reach a prompt through a coding slip.

One training screenshot is byte-identical to one probe-labelled screenshot (different episodes). It does not touch validation.

## Validation composition

| Action | Steps |
|---|---|
| click | 420 |
| scroll | 86 |
| wait | 56 |
| type | 53 |
| open_app | 45 |
| back | 29 |
| long_press | 1 |

History length: 137 steps have none (the first step of each episode), 130 have one previous action, 107 have two, 316 have three.

## Two observations that matter for interpretation

**1. The text often contains the answer for typing and app-opening steps.**

| Action | Steps | Answer string appears in the step instruction | Answer string appears in the goal |
|---|---|---|---|
| type | 53 | 53 | 52 |
| open_app | 45 | 41 | 39 |

So for these two actions a model can copy the argument from the text, and the goal is nearly as informative as the step instruction. This is a property of the dataset, not a leak, but it means "substitution works for typing" would be unsurprising.

**2. Repeated actions.** In 60 of 690 validation steps the previous action is identical to the target (mostly repeated scrolls and waits). History therefore carries some direct signal about the next action.
