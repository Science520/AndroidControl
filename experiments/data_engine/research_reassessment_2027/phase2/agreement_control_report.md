# Agreement-only control (Phase 1) — completed 2026-11-25

**Answer to the primary question: no.** Decisive selection does not outperform an agreement-only selector. Overall it is equal or slightly worse. The instruction-dependence contribution to *selection* is not supported and should be withdrawn.

## What was run

The existing pilot script (`audit/sufficiency_selection_pilot.py`, original preserved read-only as `sufficiency_selection_pilot.v1.py`) with `ARMS=agreement`. Pool, cross-fitted labels, budgets, seeds, probe, and evaluation code are unchanged; only selector sets were added. The random and decisive arms reproduce the first pilot's numbers exactly (for example 45.33% and 47.30% at 5%).

| Arm | Definition | Share of pool (step / goal + history) |
|---|---|---|
| Random | uniform | 100% |
| Agreement-only | full-input probe right; screen-only probe ignored | 59.1% / 35.3% |
| Decisive | full-input probe right and screen-only probe wrong | 39.8% / 19.7% |
| Agreement, screen-sufficient | full-input probe right and screen-only probe right | 19.3% / 15.7% |
| Agreement with decisive's action-type mix | agreement-only, sampled to decisive's exact action-type histogram | — |

Held equal across arms: candidate pool (58,438 train steps, 10,654 episodes), record budget, one screenshot per record (5,834–5,842 distinct screenshots of 5,844 records at 10%), model inputs, probe and scoring, evaluation steps (15,151 held-out train steps from 2,735 episodes; 690 official validation steps), three seeds. Action-type mix is controlled by the type-matched arms. No test data was read. Raw output: `audit/sufficiency_selection_pilot_agreement.json`.

## Results: step accuracy on the held-out fold (%), three-seed mean

| Agent | Budget | Random | Agreement-only | Decisive | Agreement, screen-sufficient |
|---|---|---|---|---|---|
| Step instruction | 5% | 45.3 | **48.8** | 47.3 | 45.1 |
| | 10% | 48.7 | 52.4 | 52.4 | 46.5 |
| | 25% | 54.5 | 56.7 | 56.6 | 52.4 |
| Goal + history | 5% | 23.6 | **33.1** | 31.5 | 30.1 |
| | 10% | 27.3 | **35.3** | 33.9 | 31.7 |
| | 25% | 31.1 | **38.0** | 35.9 | 33.9 |

## Paired differences (points, 95% episode-bootstrap interval)

| Agent | Budget | Decisive − agreement | Decisive − agreement with the same action-type mix | Agreement − random |
|---|---|---|---|---|
| Step instruction | 5% | −1.5 [−1.8, −1.1] | −1.5 [−1.9, −1.1] | +3.4 [+3.0, +3.8] |
| | 10% | 0.0 [−0.4, +0.4] | −0.2 [−0.6, +0.2] | +3.7 [+3.3, +4.2] |
| | 25% | −0.2 [−0.5, +0.2] | +0.3 [−0.1, +0.6] | +2.2 [+1.8, +2.6] |
| Goal + history | 5% | −1.5 [−1.9, −1.1] | −0.8 [−1.2, −0.4] | +9.4 [+8.9, +10.0] |
| | 10% | −1.4 [−1.8, −1.0] | −0.8 [−1.2, −0.4] | +8.0 [+7.5, +8.5] |
| | 25% | −2.1 [−2.5, −1.7] | −1.7 [−2.0, −1.3] | +7.0 [+6.5, +7.4] |

On the official validation pool (137 episodes) the decisive − agreement difference is between −3.5 and +0.5 points; every interval includes zero except goal + history at 25% (−3.5 [−5.5, −1.7]).

## What instruction dependence does do

It moves accuracy between kinds of steps without raising the total.

| Evaluation steps | Decisive − agreement, step instruction (5 / 10 / 25%) | Goal + history |
|---|---|---|
| Screen-insufficient (11,366) | +0.5 / +1.8 / +1.7 | +0.7 / +1.1 / −0.3 |
| Screen-sufficient (3,785) | −7.4 / −5.5 / −5.7 | −8.1 / −8.8 / −7.5 |

And the screen-sufficient part of the agreement set is clearly the less useful part: decisive beats "agreement, screen-sufficient" by 2.2 to 5.9 points (step) and 1.4 to 2.1 (goal + history). But adding those steps back, as agreement-only does, costs nothing overall and protects the screen-sufficient steps.

## Other observations

- Agreement-only beats a random sample with its own action-type mix by 3.6 to 5.0 points in every cell, so its gain is not class rebalancing.
- Agreement-only is a model-agreement filter of the kind already used in GUI-Libra and ColorAgent. What is new here is only the size-matched comparison against random.

## Limits

- Frozen-feature probes, with the same probe family doing the labelling and the learning. This favours agreement filtering: it selects what this probe can fit. Whether it holds for a fine-tuned VLM is untested.
- Single-seed labels, as in the original pilot (10–16% of labels flip between seeds).
- In-distribution only: the held-out fold shares apps with the pool.

## Consequence for the paper

Of the three falsifiers listed in `recommended_paper_proposal.md`, the first has occurred: agreement-only matches decisive. The selection claim reduces to known practice. What remains testable is the measurement claim (what each step depends on) and, if wanted, a controlled study of agreement filtering itself. The masked-input LoRA runs test the measurement claim and are unaffected by this result.

## GPU record

Lease `experiments/gui_factory/leases/reassessment-20261125b`, one GPU. Holder suspended 09:16:29 UTC, job exit 0, released 09:34:31, `verify_restoration.py` passed. About 18 minutes, three GPUs idle throughout.
