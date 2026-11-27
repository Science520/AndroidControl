# Minimal experiment design

Nothing here has been launched. The lease used for the pilot is released and the original holder is restored and verified (see `REPORT.md`).

## Reuse of existing code

| Need | Existing, validated component | Change required |
|---|---|---|
| LoRA fine-tuning with exposure, token and checkpoint logging | `experiments/gui_factory/learning-20261117-b1-full/scripts/train_bc.py` (Qwen2.5-VL-3B, LoRA r=8 on q/v projections, 256×28×28 max pixels, batch 1, hash-verified checkpoints, resume) | Parameterise what is now hard-coded: training file, evaluation file, seed, output directory, and which instruction field and history text go in the prompt. No change to the model, LoRA or logging code |
| Train/validation pools, sealed test, leakage audit | `experiments/data_engine/v2/splits/` | Add app identifiers from the source accessibility trees (train and validation only) |
| Frozen embeddings and probes | `experiments/data_engine/v2/A/`, `v2/lib.py` | None |
| Profiling and selection | `research_reassessment_2027/audit/natural_audit.py`, `sufficiency_selection_pilot.py` | Add the agreement-only selector; average labels over seeds |
| GPU access | Resource Manager v3 (`experiments/gui_factory/resource_manager/acquire_gpu_lease.py`) | None. See "GPU use" below for one decision that is yours |

## Step 0: one control before any VLM training (about 10 minutes of lease)

Rerun the probe pilot with two added selectors: **agreement-only** (full-input probe right, regardless of the screen-only probe) and its type-matched control, with labels averaged over three seeds. If decisive does not beat agreement-only, stop and switch to the fallback paper.

## Experiment 1: does the profile hold for a fine-tuned VLM? (analysis claim)

- **Variable changed:** the prompt input only. Four LoRA runs on the same random 10% of train (7,359 steps, three passes): screenshot only; screenshot + goal; screenshot + goal + action history as text; screenshot + step instruction.
- **Fixed:** steps, order seed, optimizer updates, image resolution, LoRA configuration.
- **Measure:** step accuracy per run on the held-out fold and validation; agreement between each step's probe label and the masked VLM's correctness.
- **Seeds:** one for the four-way comparison, three for the screenshot-only and step-instruction runs.
- This doubles as the LoRA baseline: the earlier baseline used 478 examples and scored below the majority class, so there is no usable baseline yet.

## Experiment 2: main comparison (selection claim)

Type: **data selection** only. Same model, objective, prompt format and number of training records for every arm.

| Arm | What it controls for |
|---|---|
| Random | Baseline |
| Decisive (ours) | — |
| Agreement-only | Whether instruction dependence adds anything beyond a learnability filter |
| Random with decisive's action-type mix | Class rebalancing |
| Weasel-style importance + diversity, reimplemented | Closest published selector |

- **Settings:** step-instruction agent, and goal + action-history agent.
- **Budget:** 10% of train, three seeds each: 5 arms × 3 seeds × 2 settings = 30 runs.
- **Second budget:** 25% for random, decisive and agreement-only: 18 runs.
- **Matched quantities, verified from the existing exposure logs:** records, image exposures (one screenshot per record at a fixed pixel cap, so equal by construction), optimizer updates, and non-padding tokens. Selection changes instruction length, so token totals will differ slightly; report them and, if any arm differs from random by more than 2%, add a token-matched variant of random. If exact matching is impossible, say so in the paper.
- **Evaluation:** step accuracy and action-type accuracy on the held-out train fold (subsampled to about 2,000 steps for generation cost) and on official validation; reported overall, on screen-insufficient steps, on screen-sufficient steps, and on the strict subset with no near-duplicate train screen.
- **Uncertainty:** episode-level bootstrap of the seed-averaged per-step score, paired against random; seed standard deviation reported separately.

## Experiment 3: sealed test, once

After all selections and hyperparameters are frozen and logged, evaluate the Experiment 2 checkpoints on the official test split with its unseen-app, unseen-task and unseen-category subsplits. Test labels are used for nothing else.

## Ablations (cheap, mostly probe-level)

1. Screen-insufficient only, and screen-sufficient only (already negative in the pilot; keep as evidence against the "remove easy examples" story).
2. Mixing ratio of decisive to random (0, 50, 100%).
3. History-decisive enrichment under goal instructions.
4. Number of seeds used for labels (1 versus 3 versus 5).
5. Profiling with a different frozen encoder, if one is already on disk. No new model downloads.

## Error analysis

Per action type and per sufficiency level; the 40 human-approved same-screen contrast pairs and the natural tap-versus-tap groups as a "same screen, different instruction" slice (their episodes removed from training pools first); 50 hand-read failures per main arm.

## GPU cost, from the measured baseline throughput

The existing baseline processed about 3 training examples per second on one A100 (478 examples × 3 passes plus evaluation in 481 seconds).

| Block | Runs | GPU-hours each (train + evaluation) | Total |
|---|---|---|---|
| Experiment 1 | 8 | ~3 | ~24 |
| Experiment 2 at 10% | 30 | ~3 | ~90 |
| Experiment 2 at 25% | 18 | ~6 | ~108 |
| Test evaluation | 48 checkpoints | ~1.5 | ~72 |
| **Total** | | | **~295** |

These are estimates scaled from one small run; the first real run will correct them. Generation time per evaluation example has not been measured at scale.

## GPU use: one decision for you

The original holder has no subset mode, so every lease suspends it on all four GPUs, while the current controller hands the job one GPU. The pilot therefore left three GPUs idle for 38 minutes. For the training grid that would waste three quarters of each lease. Two ways to avoid it:

- **Run four jobs per lease**, one per GPU, by letting the leased job see all four affected GPUs. This is a small change to how the validated controller passes the device list, so I have not made it. It needs your approval.
- Keep the controller as is and accept one GPU per lease: about 295 hours of holder downtime instead of about 75.

I recommend the first. Probe jobs should also be batched into one lease, since they are CPU-bound at about 33% GPU utilisation.

## Minimum viable paper versus optional

- **Minimum:** Step 0, Experiment 1, Experiment 2 at 10%, Experiment 3, ablations 1–2, the audit.
- **Optional, in this order:** 25% budget; ablations 3–5; an influence-based baseline (LESS-style projected gradients); a second dataset; online evaluation.
