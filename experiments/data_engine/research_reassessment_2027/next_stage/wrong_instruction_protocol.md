# Wrong-instruction (conflicting-context) experiment: protocol

Protocol version `wi-v1`, frozen 27 November 2026 before any inference. Run directory: `cross_condition/wrong_instruction/runs/wi_20261127a/` (smoke: `wi_20261127a_smoke/`). No training. Validation data only; test data is not read.

## Question

When the text in the prompt conflicts with the screenshot and the true next action, what does each fine-tuned checkpoint do? Four behaviours are distinguished: it does what the wrong text says; it ignores the text and behaves as it does with no text; it takes only the kind of action from the text and the target from the screen; it still produces the true action.

A fall in accuracy alone cannot tell these apart, so the outcome is a set of agreement rates, not one accuracy number.

## Intervention

The recipient step keeps its own screenshot and, where the layout has one, its own history. One text field is replaced by the same field of a donor step from a different episode. The prompt layout is one of the two frozen canonical layouts from `interventions.py`, used unchanged.

| Cell | Layout | Replaced field | Donor pairing |
|---|---|---|---|
| `I3_wrongstep_random` | `Instruction: <text>` | step instruction | random |
| `I3_wrongstep_mismatched` | same | step instruction | mismatched |
| `I2_wronggoal_random` | `Goal: <text>` + own previous actions | goal | random |
| `I2_wronggoal_mismatched` | same | goal | mismatched |

| Checkpoint | Cells | Layout seen in training? |
|---|---|---|
| C (step instruction) × 3 seeds | both step cells | yes |
| A (screenshot only) × 3 seeds | both step cells | no (OOD) |
| B (goal + history) × 3 seeds | both goal cells | yes |
| B × 3 seeds | `I3_wrongstep_random` | no (OOD) |

21 cells × 690 validation steps = 14,490 generations.

## Donor pairing

Built by `build_pairing.py`, fixed by hash order with no random seed. Re-run today: the four pairing files are byte-identical to those written on 26 November.

- **Random:** the first step in hash order from another episode whose text differs from the recipient's (for step instructions, also from an episode with a different goal).
- **Mismatched:** additionally, the donor's true action has a different type from the recipient's and the two texts share no content word.

Audit (`pairing_audit.json`), step-instruction donors: no same-episode donor, no identical text, no same-goal donor in either pairing. Random: 266 donors have the recipient's action type, 8 have an identical action. Mismatched: 0 and 0; 414 distinct donors, one used at most 12 times. Goal donors: 16 identical actions under random, 0 under mismatched.

## What the model process may see

The generator (`wrong_eval.py`) keeps seven fields of each validation row (ids, screenshot path and hash, goal, step instruction, history) and discards everything else at load time, including the target. It never scores against a target. A prompt builder receives only the fields its layout allows. Checked on CPU for all 2,760 prompts of the four cells: none contains the recipient's own replaced text, the recipient's target, the donor's target or any action later than the current step.

Recipient and donor targets appear only in evaluator-side records written afterwards by `wrong_analyse.py` under `runs/<id>/evaluator/`.

Saved per prediction: recipient id, donor id, donor text, exact user text and its hash, hash of the full prompt, screenshot hash, raw output, parsed output or parse error, token counts, timing. Saved per cell: checkpoint and adapter hash, config hash, pairing file hash, code hashes, decoding settings.

Unchanged from the cross-condition run: system prompt, pixel limits, greedy decoding with 96 new tokens, batch 1, strict JSON parser.

## Outcomes (all fixed now)

For every prediction, against three references:

1. **Recipient's true action:** type correct, step correct (the usual score).
2. **Donor's true action:** type agreement for every donor; full agreement for scroll (direction), type (text), open_app (app name), back and wait. For click and long-press donors only type agreement is scored, because the donor's coordinates belong to another screenshot.
3. **The checkpoint's own prediction without that text:** same action type; same full action (clicks within the 0.14 tolerance). Reference cells already exist: C `I0_Cm` (and `I0`), A native `I0`, B `IH_Bm` for a wrong goal with history kept and `I0` for a wrong step instruction.

Reported for each cell, per seed and seed-averaged, overall and split by recipient action type and donor action type, and on the originally-correct and originally-wrong subsets. Invalid outputs stay in every denominator.

Cases reported separately, never pooled with the rest:

- Donor action identical to the recipient's (following the wrong text is also correct).
- Donor and recipient of the same type under the random pairing (mostly click with click): here "took the action type from the text" and "ignored the text" cannot be told apart by type, so the informative quantity is whether the click still lands on the recipient's true target.
- Donor actions that can be carried out on any screen (scroll, back, wait, open_app, type) versus those that need a particular element (click, long press).

Primary comparison: full-agreement-with-donor rate under the mismatched pairing, for C (native layout) and A (never trained with instructions).

## Statistics

Per-step indicators are averaged over the three seeds. Intervals are a two-way bootstrap that resamples recipient episodes and donor episodes independently (4,000 draws), so re-used donors do not make intervals too narrow. Contrasts between cells are paired on recipient steps. Seeds are never counted as extra episodes.

## Smoke test and gates

Seed-1 checkpoints of A, B and C, plus seed 2 of C, run their cells on the first 40 ids of the existing smoke sample (320 generations). Gates: checkpoints and frozen files match their hashes; every saved prompt equals the specification rebuilt on CPU; no forbidden text in any prompt; donor ids match the pairing files; outputs parse; nothing under `lora/` or `cross_condition/predictions/` changes; the ECHO holder is restored and verified. Low accuracy is a result, not a gate.

Nothing in the prompts or the outcome definitions is changed after the smoke test.

## Frozen hashes (sha256, first 16)

| File | Hash |
|---|---|
| `wrong_eval.py` | `5f4d2073876fa608` |
| `wrong_interventions.py` | `cba39cf151a720fb` |
| `../interventions.py` (unchanged since 26 November) | `a2cce362cc1cd0da` |
| `build_pairing.py` | `b28474f40e3da768` |
| `pairing_step_instruction_random.json` | `af7124e266970c6d` |
| `pairing_step_instruction_mismatched.json` | `5a273140724d7d64` |
| `pairing_goal_random.json` | `02179c0f65b6be87` |
| `pairing_goal_mismatched.json` | `cb19544191b3585a` |

The generator refuses to start if any of the first three or the pairing files differ from the hashes stored in the run's `plan.json`.

## Compute

One process per GPU, as before. The host's CPU quota is already being throttled (about 8% of scheduler periods), and generation is CPU-limited, so running more than four processes would slow every job and the Pancancer jobs sharing the quota. Expected: 4.3 GPU-hours, about 70 minutes of holder downtime.

## Addendum: smoke result and freeze (27 November, 09:06 UTC)

Lease `wronginstr-smoke-20261127`, 08:58:48–09:04:08 UTC, four jobs, all exit 0. Correction to the text above: the smoke plan ran nine cells × 40 steps = 360 generations, not 320, because the seed-2 checkpoint of C ran both of its cells.

All gates passed (`runs/wi_20261127a_smoke/run_check.json`): 9 of 9 cells; every saved prompt equals the specification rebuilt on CPU; every donor id equals the pairing file; no recipient text, recipient target or donor target in any prompt; no target field in any model-side record; 0 invalid outputs; frozen files match; nothing under `lora/` or `cross_condition/predictions/` changed; ECHO holder restored, `verify_restoration.py` passes.

Raw prompts and outputs were read for every cell (two examples each are stored in `run_check.json`). The evaluator was dry-run on the smoke outputs to test its code; its numbers on 40 steps are not results.

Nothing was changed after the smoke test: same prompts, same pairings, same code hashes, same outcome definitions. The full run uses `runs/wi_20261127a/plan.json`.
