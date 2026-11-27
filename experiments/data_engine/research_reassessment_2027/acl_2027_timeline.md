# Timeline to the ARR deadline (4 January 2027)

Today is 25 November 2026: five weeks and five days. GPU plans assume leases through Resource Manager v3 with the original holder restored after every job, no interruption of Pancancer jobs, and four GPUs available only part of the time. GPU-hour figures are estimates from one small baseline run.

| Week | Dates | Work | Gate at the end of the week |
|---|---|---|---|
| 1 | 25 Nov – 1 Dec | Step 0 control (agreement-only selector, seed-averaged labels; one short lease). Extract app identifiers for train and validation. Parameterise the existing `train_bc.py`. Smoke-run one 10% LoRA job to measure real throughput and generation time. Reimplement Weasel-style scoring. Your decision on four-GPU leases and on the 120-step audit | **Go/no-go on the selection claim:** decisive must beat agreement-only on the held-out fold. If not, switch to the fallback analysis paper now |
| 2 | 2 – 8 Dec | Experiment 1 (masked-input LoRA runs, ~24 GPU-h). Start Experiment 2 at 10% (~90 GPU-h). Human audit (2–3 h of your time). Draft introduction, related work and method | **Profile transfer:** the instruction-masked VLM must be more accurate on probe-labelled screen-sufficient steps. If not, stop and reconsider |
| 3 | 9 – 15 Dec | Finish Experiment 2 at 10%. Probe-level ablations. Statistical analysis with episode bootstrap. Draft experiments section | Main table exists with three seeds |
| 4 | 16 – 22 Dec | Experiment 2 at 25% (~108 GPU-h) if week 3 is positive. Error analysis. Freeze selections and hyperparameters, log their hashes | Everything frozen before test is touched |
| 5 | 23 – 29 Dec | Sealed test evaluation, once (~72 GPU-h). Full draft. Literature re-search for November–December preprints. Internal review by a co-author | Complete draft by 29 Dec |
| 6 | 30 Dec – 4 Jan | Revisions, limitations and ethics statements, reproducibility checklist, re-check every cited number against PDFs, submit | Submit by 3 Jan, one day of margin |

## Minimum viable paper

Step 0, Experiment 1, Experiment 2 at 10% with three seeds under both instruction levels, the audit, one test evaluation. About 190 GPU-hours.

## Optional, cut in this order if time runs short

1. Second dataset.
2. Influence-based baseline.
3. Ablations beyond the mixing ratio.
4. The 25% budget.

## Risks to the schedule

- **GPU availability.** With one GPU per lease the minimum paper needs about 190 hours of holder downtime; with four jobs per lease about 50. This is the largest schedule risk and depends on your decision in `minimal_experiment_design.md`.
- **Throughput estimates** come from a 478-example run and could be off by a factor of two.
- **Holiday week** overlaps the test evaluation and internal review.
- **Negative Step 0.** Costs one day; the fallback paper then needs only Experiment 1, the ablations and the audit, about 60 GPU-hours.
