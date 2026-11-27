# Main selection comparison at a 10% budget (Phase 6) — plan only, nothing launched

Run this only after you have reviewed `agreement_control_report.md` and `masked_input_lora_report.md`.

## What the agreement control changes

At the probe level, decisive selection does not beat agreement-only. So this comparison can no longer be framed as a test of our method. It is now a test of two narrower questions on a real VLM:

1. Does **agreement filtering** beat random at a matched budget? (Probe evidence: +2 to +4 points with step instructions, +7 to +9 with goal + history. It is known practice, but a size-matched control was not found in the literature.)
2. Does requiring instruction dependence on top of agreement change anything? (Probe evidence: no overall gain; accuracy moves from screen-sufficient steps to screen-insufficient ones.)

Whether question 1 alone is worth a 100+ GPU-hour comparison is your call. I would run it only if the masked-input results confirm the profile, because the paper would then be the analysis with this as one controlled section.

## Arms (as you listed)

| # | Arm | Definition |
|---|---|---|
| 1 | Random | uniform over the pool |
| 2 | Agreement-only | full-input probe right, label averaged over three probe seeds |
| 3 | Decisive | full-input probe right and screen-only probe wrong |
| 4 | Action-type-matched random | random with arm 3's action-type histogram |
| 5 | Decisive with an explicit learnability control | arm 3 compared against arm 2 resampled to arm 3's action-type histogram, so the pair differs only in the screen-only condition |

Arms 2, 3 and 5 share the learnability condition, so 3 versus 5 isolates instruction dependence, and 2 versus 1 isolates agreement.

## Protocol

- **Code:** `lora/train_masked.py` unchanged, with `--train-file` pointing at each arm's selection. Same model revision, LoRA, optimizer, schedule, image cap, prompt format as the masked-input runs.
- **Agent setting:** step instruction first. Goal + history only if the first is informative.
- **Pool:** the train pool minus the 600 probe-labelled evaluation episodes and the review-candidate episodes. Labels are recomputed by cross-fitting inside that pool so no evaluation step influences selection.
- **Budget:** 10% of the pool (about 7,200 steps), one pass order per seed, the same number of optimizer updates in every arm.
- **Seeds:** three. The seed changes the selection draw, the data order and the LoRA initialisation together; report seed standard deviation separately from episode-level intervals.
- **Matched quantities, from the exposure logs the script already writes:** records, image exposures (one per record), optimizer updates. Non-padding tokens will differ slightly because instruction length differs between arms: report the totals, and if any arm differs from random by more than 2%, add a token-matched random arm.
- **Evaluation:** official validation (690 steps) and the 600 probe-labelled held-out steps; step accuracy, action-type accuracy, balanced accuracy, macro-F1, coordinate error, strict validity; overall and by probe category.
- **Statistics:** episode-level paired bootstrap of the seed-averaged per-step score against random and against agreement-only.
- **Learning curves:** validation loss every 250 updates is already logged; add generation on a 200-step subset at 25/50/100% of training.
- **Test data:** not used for selection or tuning. One sealed evaluation only if the paper goes ahead.

## Cost, from the measured throughput of the current runs

Measured in the seed-1 masked-input runs (four jobs per lease, see `masked_input_lora_report.md`): 0.68–0.88 s per training exposure (2.7–3.5 s per optimizer update) and 1.1–1.5 s per generated evaluation example. Training is limited by CPU image preprocessing under the shared 60-core quota, not by the GPUs (mean GPU utilisation 22–32%).

| Block | Runs | GPU-hours each | Total |
|---|---|---|---|
| 5 arms × 3 seeds, step instruction, 7,200 steps × 2 passes (14,400 exposures) + 1,290 evaluation generations | 15 | 3.2–4.0 | 48–60 |
| Same for goal + history (optional) | 15 | 3.2–4.0 | 48–60 |

With four jobs per lease, 15 runs is 12–15 hours of holder downtime.

## Claims this comparison can and cannot support

- It can show whether agreement filtering improves a real GUI VLM at a matched budget.
- It cannot support "instruction dependence explains the gain" unless arm 3 beats arm 2 and arm 5's contrast is positive, which the probe results do not predict.
- It says nothing about unseen apps until app identifiers are extracted and a held-out-app split is added.
