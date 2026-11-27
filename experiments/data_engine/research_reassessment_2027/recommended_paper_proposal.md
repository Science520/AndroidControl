> **Corrected on 26 November 2026.** Some novelty claims in this file are withdrawn; see `literature_correction_v2_20261126.md`. The text below is the 25 November version, unchanged (also kept as `recommended_paper_proposal.v1_20261125.md`).

# Recommended paper

**Working title.** What Does a GUI Step Depend On? Input-Sufficiency Profiling for Data-Efficient GUI Agents

## One-paragraph claim

GUI demonstrations mix steps of very different kinds: some actions are determined by the screenshot alone, some by the goal, some only with history, some only with a step-level instruction. We measure this for every step without annotation, using cross-fitted predictors that see nested subsets of the input. On AndroidControl about a quarter of steps are screen-sufficient, and history matters only when the instruction is goal-level. We then show that a training budget filled with *decisive* steps (not predictable from the screen, predictable from the full input) trains a better agent than a random budget of the same size.

The first two sentences already have evidence. The last sentence has probe-level evidence and one missing control; it is the hypothesis the main experiments test.

## Central algorithmic contribution: sufficiency profiling and decisive-step budgeting

1. **Profile.** For input sets S (screen), S+G (goal), S+G+H (history), S+L (step instruction), train a cheap predictor per set with episode-level cross-fitting, several seeds, and record for each step the probability that each predictor gets the action right.
2. **Label.** A step's *instruction dependence* is the full-input success probability minus the screen-only one. Its *history dependence* is the S+G+H probability minus the S+G one. A step is decisive when the screen-only predictor fails and the full-input predictor succeeds.
3. **Budget.** Given a record budget, sample uniformly from decisive steps (for the agent's own input setting), with random fill if the set is too small.

It is a data selection method. It changes neither the model, the objective nor the data content. No augmentation is involved.

## Why it is novel (to the extent searched)

- No instruction-blind measurement on GUI navigation data was found. The nearest evidence is in robot policies.
- No per-step history-dependence measurement, and no history-by-granularity analysis, was found.
- Per-example instruction dependence has been used as a loss term in robotics (LangForce) but not to characterise or budget data.
- Selection for agent trajectories exists (Weasel) and agreement filters exist (GUI-Libra). Neither uses what the step depends on.

These are "not found in the listed queries", not proofs of absence. A re-search is scheduled before submission.

## What the closest prior work does, and what we add

| Work | What it does | What we add |
|---|---|---|
| Weasel (ICML 2026) | Selects web trajectory steps by goal–page similarity plus diversity | Mobile screenshots; a signal defined by which input determines the action; random and agreement controls at matched budgets |
| GUI-Libra (preprint) | Drops steps where a VLM's re-predictions disagree with the label | Separates "learnable" from "learnable only with the instruction"; size-matched controls, which GUI-Libra lacks |
| LangForce (robotics) | Vision-only prior versus language-conditioned policy; PMI as a loss | The measurement on GUI data, with goal, history and step levels; use for data budgeting |
| HiconAgent (CVPR 2026) | Notes that samples differ in useful history length | A per-step measure and its interaction with instruction granularity |

## Evidence in hand (frozen-feature probes; details in `dataset_opportunity_audit.md`)

- Screen-sufficient share: 24.5% of 73,589 train steps. Validation step accuracy by input: 22.3 (screen), 32.5 (screen + history), 29.0 (screen + goal), 37.0 (goal + history), 60.4 (step instruction).
- Decisive selection versus random on 15,151 held-out steps: +2.0 / +3.7 / +2.1 points at 5/10/25% with step instructions and +7.9 / +6.6 / +4.9 with goal + history, all intervals excluding zero, replicated on official validation, and 3–4 points above an action-type-matched random control.

## What is not established

1. Whether the gain survives an **agreement-only** control. If it does not, the selection claim reduces to known practice.
2. Whether probe-derived labels transfer to a fine-tuned VLM.
3. Whether the gain holds on unseen apps. No app identifiers are in the converted records yet.
4. Label stability: 10–16% of single-seed labels flip between seeds.

## Datasets

AndroidControl only for the core paper: train for profiling and selection, a held-out fold of train episodes and the official validation pool for development, the official test split once at the end. A second dataset is optional.

## Manual annotation actually needed

About 120 steps (roughly 2–3 hours) to sanity-check what the sufficiency levels mean. No relation annotation. See `annotation_reduction_strategy.md`.

## What can be finished before 4 January

The profiling analysis, the VLM confirmation with masked inputs, one main comparison at a 10% budget with three seeds under both instruction levels, a 25% budget for three selectors, the audit, and one sealed test evaluation. See `minimal_experiment_design.md` and `acl_2027_timeline.md`.

## Results that would falsify the hypothesis

| Outcome | Consequence |
|---|---|
| Agreement-only selection matches decisive selection (difference interval includes zero at 10% in both settings) | Instruction dependence adds nothing to selection. Drop the selection claim; submit the profiling analysis with the negative selection results |
| Fine-tuned Qwen with decisive data is not better than random at 10% (interval includes zero or is negative on both held-out and validation, both settings) | Selection claim false for VLMs; same fallback |
| An instruction-masked fine-tuned VLM is no more accurate on probe-labelled screen-sufficient steps than on other steps | The profile is a property of the probe, not of the data. The analysis claim fails too, and the paper should not be submitted in this form |
| Decisive selection wins in-distribution but loses to random on unseen-app test subsplits | Report as a limitation; the claim narrows to in-distribution efficiency |

## Fallback paper

If the selection claim fails but the profile transfers, the paper is an analysis: what GUI steps depend on, why history helps only under goal instructions, and why six selectors (including relational and agreement-based ones) do not beat random. That is a weaker submission, more suited to Findings.
