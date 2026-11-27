# Human audit sample (Phase 5) — prepared, not uploaded

No Label Studio project was created or modified. The sample exists only as local files in `phase2/human_audit/`.

## Purpose

Test whether the frozen-feature sufficiency categories correspond to human judgement: are "screen-sufficient" steps really choosable from the screenshot, do "history-required" steps really need the previous step, and are "unresolved" steps noisy labels or just hard?

## Sample

- **Size:** 120 steps, 24 from each of the five categories (screen sufficient, goal required, history required, step instruction required, unresolved). I originally proposed four cells of 30; you listed five strata, so it is five of 24.
- **Source:** the 600 probe-labelled held-out train steps (`lora/data/eval_probe_labelled.jsonl`): one step per episode, excluded from all LoRA training, and evaluated by every masked-input run. Each audited step will therefore have a probe category, VLM predictions under three input conditions, and a human judgement.
- **Sampling:** uniform within category, seed 20261125, presentation order shuffled. Script: `human_audit/build_sample.py`.
- **Composition:** 76 clicks, 15 scrolls, 13 text inputs, 6 open-app, 5 wait, 5 back. 93 of 120 have at least one previous step.
- No test data. All 120 screenshots exist on disk.

## Files

| File | Content | SHA-256 (first 12) |
|---|---|---|
| `human_audit/audit_items.jsonl` | What the reviewer sees: screenshot, episode goal, exact step instruction, recorded action, up to three previous steps with their screenshots. No category and no model output | `6b6376cd5bef` |
| `human_audit/audit_key_private.jsonl` | Item id → probe category and per-input probe correctness | `007464a26581` |

Both are read-only. Human labels, when they exist, go in a third file keyed by item id, so predictions and human labels never share a file.

## Proposed questions (single choice, no boxes)

1. Is the recorded action a valid response to the step instruction on this screen? (yes / no / cannot tell)
2. Knowing only the episode goal, could you choose this action from this screenshot? (yes / no / cannot tell)
3. If not: would seeing the previous step change that? (yes / no / not applicable)
4. Without any goal or instruction, is this action the obvious one on this screen? (yes / no)

Question 4 tests "screen sufficient", 2 tests "goal required", 3 tests "history required", 1 tests label validity (relevant to "unresolved").

## Estimated review time

About one minute per step without box drawing: **2 to 2.5 hours** for 120 steps. For comparison, Project 12 took a median of 3.8 minutes per task because of box correction.

## Statistical reach

With 24 per category the 95% interval on a proportion is roughly ±18 points. That separates 90% from 55%, not 80% from 70%. If two categories come out within each other's intervals, add 16 per category (40 total per category, about 1.3 more hours).

## What I need from you

Approval to create one new Label Studio project for these 120 items with the four questions above, or a different form. Until then nothing is uploaded.
