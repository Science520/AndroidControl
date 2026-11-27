> **Corrected on 26 November 2026.** Some novelty claims in this file are withdrawn; see `literature_correction_v2_20261126.md`. The text below is the 25 November version, unchanged (also kept as `REPORT.v1_20261125.md`).

# Research reassessment for ACL 2027 — final report (2026-11-25)

## Recommendation

**Replace relational utility as the paper's centre.** The one primary direction I recommend is:

> **Input-sufficiency profiling of GUI demonstrations, with decisive-step budgeting.** Measure, for every step and without annotation, whether the action is determined by the screenshot alone, the goal, the history or the step instruction. Then fill a training budget with steps that the screen alone does not determine but the full input does.

The measurement has solid evidence already. The selection method has positive probe-level evidence and one missing control, which is the first thing to run.

## Why relational utility should be replaced

- The natural supply is too small and skewed: 145 cross-episode contrast pairs on byte-identical screens; on pixel-near screens, 80% of the 94,019 pairs are launcher screens with two "open app" actions; 40 groups with two intents and two wordings.
- The utility score was 7–12 points below random at 2–10% budgets, and pair-preserving selection was indistinguishable from random.
- Others are formalising pairwise data interactions with stronger tools (interaction-aware influence, 2026 preprint).
- It needs the annotation you want to avoid: 45 tasks took you 5.7 hours.

One correction to the background summary: alignment-based "quality" selection did not beat random. Its difference was +0.1 to +2.0 points with every interval including zero, and −3.2 points under goal instructions.

## Why the recommended direction is novel

Within the searches done (about 190 verified entries, see `literature_review.md`), no paper was found that:

- reports GUI navigation accuracy with the instruction removed (this exists only for robot policies);
- measures which steps need history, or crosses history with instruction granularity;
- uses per-step instruction dependence to characterise or select GUI training data.

"Not found" rests on a limited number of queries and is not proof of absence.

## Closest prior work, and what we add

- **Weasel (ICML 2026)** selects web trajectory steps by goal–page similarity and diversity. We add mobile screenshots, a signal defined by what determines the action, and matched random and agreement controls.
- **GUI-Libra (preprint)** filters steps by model–label agreement without a size-matched control. We separate "learnable" from "learnable only with the instruction" and test both against random.
- **LangForce (robotics)** contrasts vision-only and language-conditioned policies and uses the gap as a loss term. We bring the measurement to GUI data, extend it to goal, history and step levels, and use it for data budgeting.

## Evidence produced in this reassessment

All on AndroidControl train and validation with frozen-feature probes. No VLM was trained and no test data was read.

| Finding | Number |
|---|---|
| Steps solved from the screenshot alone | 24.5% of 73,589 train steps |
| Validation step accuracy: screen / screen + goal / + history / step instruction | 22.3 / 29.0 / 37.0 / 60.4% |
| History without any instruction | 32.5%, above goal without history |
| Decisive selection versus random, step-instruction agent (5 / 10 / 25%) | +2.0 / +3.7 / +2.1 points |
| Decisive selection versus random, goal + history agent | +7.9 / +6.6 / +4.9 points |
| Decisive versus random with the same action-type mix | +3.0 to +4.2 points |
| Dropping screen-sufficient steps without the learnability condition | 2 to 7 points worse than random |

Selection differences are on 15,151 held-out steps from 2,735 episodes, three seeds, with 95% intervals excluding zero, and replicate on official validation.

**What this does not show.** The decisive set also requires the full-input probe to be right, which is an agreement filter. The pilot has no agreement-only arm, so the share of the gain due to instruction dependence is unknown. Transfer from probes to a fine-tuned VLM is untested. Unseen-app behaviour is untested.

## Datasets

AndroidControl alone supports the core paper. The other six datasets are not on disk beyond samples, and I measured nothing on them.

## Manual annotation actually needed

About 120 steps (2–3 hours) to check what the sufficiency levels mean. Pause Project 12 and keep its 40 approved pairs as an evaluation slice. Details in `annotation_reduction_strategy.md`.

## What can be completed before 4 January

The agreement-only control, the masked-input VLM runs, the main comparison at a 10% budget with three seeds under both instruction levels, the audit and one sealed test evaluation: about 190 GPU-hours. A 25% budget if week 3 is positive. See `acl_2027_timeline.md`.

## What would falsify the hypothesis

- Agreement-only selection matches decisive selection: the selection claim reduces to known practice.
- Fine-tuned Qwen on decisive data is not better than on random data at 10%.
- An instruction-masked VLM is no more accurate on steps the probe calls screen-sufficient: the profile is a probe artefact, and the paper should not go out in this form.

If only the first two happen, the fallback is an analysis paper on what GUI steps depend on, which is a weaker submission.

## GPU status for this reassessment

- The probe analyses ran under one Resource Manager v3 lease (`experiments/gui_factory/leases/reassessment-20261125a`). An earlier launch failed on argument parsing before anything was suspended.
- The holder was suspended at 08:17:59 UTC and restored at 08:55:50, about 38 minutes. Both jobs exited 0. `verify_restoration.py` passed.
- During the lease the only compute process on any GPU was our probe job on GPU 0, at about 33% utilisation and 1.3–7.4 GB; GPUs 1–3 were idle at 0% and 0 MiB.
- After release, the holder supervisor (PID 64279, same executable, arguments and working directory as captured) runs four workers, one per GPU, at 83–86% utilisation and 545 MiB each. The holder is an artificial load and has no checkpoints. No Pancancer process was signalled.
- Two things went less well. I first ran the probes on CPU, where they competed with Pancancer jobs under the shared 60-core quota; I stopped my own processes after about 12 minutes. And the lease idled three GPUs because the holder has no subset mode while the controller gives the job one GPU.

## Decisions for you

1. Approve the direction change, or tell me which part to keep.
2. Allow leased jobs to use all four GPUs (a small change to the validated controller), or keep one GPU per lease at roughly four times the holder downtime.
3. Approve the 120-step audit project, or not.
4. Whether to run the agreement-only control now (about 10 minutes of lease).

Nothing further has been launched: no training, no Label Studio changes, no downloads.

## Files

| File | Content |
|---|---|
| `literature_review.md` | Synthesis, closest-work table, four area tables with links and verification status |
| `dataset_opportunity_audit.md` | Per-dataset status and the five opportunities, with measurements |
| `five_research_directions.md` | Six directions on the twelve criteria |
| `relational_utility_critical_review.md` | Answers to the nine questions |
| `recommended_paper_proposal.md` | Claim, algorithm, novelty, falsifiers, fallback |
| `minimal_experiment_design.md` | Experiments, controls, reuse of existing code, GPU cost |
| `annotation_reduction_strategy.md` | Project 12 recommendation and the 120-step audit |
| `acl_2027_timeline.md` | Week-by-week plan with gates |
| `decision_matrix.csv` | Scores per direction |
| `audit/` | Scripts, logs and raw results behind every number above |
