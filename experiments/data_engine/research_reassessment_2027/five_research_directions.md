> **Corrected on 26 November 2026.** Some novelty claims in this file are withdrawn; see `literature_correction_v2_20261126.md`. The text below is the 25 November version, unchanged (also kept as `five_research_directions.v1_20261125.md`).

# Six research directions compared

Evidence refers to `dataset_opportunity_audit.md`; prior work to `literature_review.md`. "Probe" means a small classifier on frozen Qwen2.5-VL embeddings, not a fine-tuned agent. Scores are in `decision_matrix.csv`.

## A. Instruction–action alignment as data valuation

1. **Question.** Can an out-of-fold alignment score identify useful and harmful GUI training examples?
2. **Hypothesis.** Keeping the top-aligned fraction beats random at equal budget.
3. **Contribution.** Cross-fitted alignment scoring with negative-sampling analysis.
4. **Closest work.** GUI-Libra and ColorAgent (agreement filters), HATS (alignment for synthetic data), CLIP-score filtering. COINCIDE reports CLIP-score below random at 20%.
5. **Datasets.** AndroidControl.
6. **Annotation.** A quality audit of a few hundred steps, since no quality labels exist.
7. **Baselines.** Random, agreement filter, Weasel-style importance + diversity.
8. **Metrics.** Step accuracy at matched budgets; detection AUC against audited errors.
9. **Failure modes.** Already observed: selection by this score is within noise of random at every budget, and the score has AUC 0.47–0.52 for the probe-defined targets.
10. **Time.** 2 weeks. 11. **Statistics.** Fine. 12. **ACL fit.** Weak: mechanism already in use, our evidence is null.

**Assessment: reject.**

## B. Context-aware selection (need for history)

1. **Question.** Do steps differ in how much they need previous observations, and does selecting by that need improve training efficiency?
2. **Hypothesis.** Under goal-level instructions, a training set enriched in history-decisive steps beats random at equal budget for a history-conditioned agent.
3. **Contribution.** A per-step history-dependence measure from with/without-history cross-fitted predictors.
4. **Closest work.** HiconAgent (qualitative, training-time history-length sampling), keyframe-focused imitation (ICML 2021), MemGUI-Bench. No per-step measure or selection found.
5. **Datasets.** AndroidControl. 6. **Annotation.** Sanity audit only.
7. **Baselines.** Random, type-matched random, agreement filter, keyframe (action change-point) weighting.
8. **Metrics.** Step accuracy under goal instructions, by history-dependence stratum.
9. **Failure modes.** In the pilot the history-enriched mix gains +2.9 to +4.8 over random but is no better than the plain "decisive" mix. Under step instructions history adds nothing, so the story covers only one setting.
10. **Time.** 3 weeks. 11. **Statistics.** Fine with the 2,735-episode held-out fold. 12. **ACL fit.** Moderate.

**Assessment: keep as one axis of the recommended direction, not as a paper on its own.**

## C. Decision-sensitive selection (instruction dependence)

1. **Question.** Does it help to train on steps whose action is not determined by the screenshot alone but is determined once the instruction is given?
2. **Hypothesis.** At equal budgets, selecting such "decisive" steps beats random and beats an agreement-only filter.
3. **Contribution.** A per-step instruction-dependence label from a screen-only versus full-input predictor pair, used for budgeting.
4. **Closest work.** LangForce (per-sample instruction–action PMI as a loss term, robotics), partial-input baselines and ensemble debiasing in NLP, pointwise V-information, GUI-Libra (agreement filter). No use for GUI data found.
5. **Datasets.** AndroidControl. 6. **Annotation.** Sanity audit only.
7. **Baselines.** Random, type-matched random, agreement-only, screen-insufficient-only, Weasel-style.
8. **Metrics.** Step accuracy overall and on screen-insufficient steps; unseen-app test subsplits.
9. **Failure modes.** The agreement-only control may explain the whole gain. Probe labels may not transfer to a VLM. Accuracy on screen-sufficient steps drops by 0.5–2.6 points under step instructions.
10. **Time.** 3–4 weeks. 11. **Statistics.** Pilot intervals are ±0.5 points on held-out; VLM runs will be noisier. 12. **ACL fit.** Good.

**Assessment: the method half of the recommendation.**

## D. Relational utility from natural relations

1. **Question.** Do naturally occurring relations between training examples improve learning at matched budgets?
2. **Hypothesis.** Co-selecting related examples beats selecting them independently.
3. **Contribution.** Pair- or group-preserving selection.
4. **Closest work.** Interaction-aware influence (2605.15675), GRASP, Tensor Network Datamodels, D2 Pruning, TSS++.
5. **Datasets.** AndroidControl. 6. **Annotation.** High: relation validity needs review.
7. **Baselines.** Random, individual selection with the same score, graph-based pruning.
8. **Metrics.** Paired consistency on contrast groups; step accuracy.
9. **Failure modes.** Observed: 7–12 points below random at 2–10%; pair-preserving indistinguishable from random; only 40 two-by-two groups; 80% of natural contrast pairs are launcher screens.
10. **Time.** 5+ weeks with annotation. 11. **Statistics.** Underpowered. 12. **ACL fit.** Would need a positive result we do not have.

**Assessment: reject as the paper's centre. See `relational_utility_critical_review.md`.**

## E. Cross-dataset instruction–action generalisation

1. **Question.** Does alignment-based selection transfer across datasets and instruction styles?
2. **Hypothesis.** A selector trained on one dataset improves budgets on another.
3. **Contribution.** Cross-dataset scoring.
4. **Closest work.** OS-Atlas, AGUVIS, UI-TARS (multi-dataset training), GUI-Libra (multi-dataset filtering).
5. **Datasets.** Needs AMEX (94 GB) or CMGUI (175 GB) and new adapters. 6. **Annotation.** Low.
7. **Baselines.** Random per dataset; pooled training.
8. **Metrics.** Cross-dataset step accuracy.
9. **Failure modes.** Depends on idea A, which is null in-domain. Download and conversion eat two weeks.
10. **Time.** 5–6 weeks. 11. **Statistics.** Unknown. 12. **ACL fit.** Weak without a working in-domain signal.

**Assessment: reject for this deadline.**

## F. Input-sufficiency profiling of GUI demonstrations (analysis)

1. **Question.** For each step of a GUI demonstration, which input makes the action predictable: the screenshot, the goal, the history, or the step instruction?
2. **Hypothesis.** A substantial share of steps is screen-sufficient; history matters only when the instruction is goal-level; the high-level/low-level gap decomposes into measurable parts.
3. **Contribution.** A nested, cross-fitted partial-input measurement that needs no annotation, applied to a standard GUI dataset, and confirmed with instruction-masked fine-tuning of a VLM.
4. **Closest work.** Instruction-masked robot policies (LangForce, LIBERO-Plus), hypothesis-only and language-prior analyses in NLP and VQA. No instruction-blind or per-step history measurement was found for GUI navigation.
5. **Datasets.** AndroidControl; optionally one goal-only dataset. 6. **Annotation.** A 120-step sanity audit.
7. **Baselines.** Majority class; each partial-input condition is a baseline for the next.
8. **Metrics.** Step accuracy per input condition with episode-level intervals; share of steps per sufficiency level; agreement between probe labels and VLM behaviour.
9. **Failure modes.** A fine-tuned VLM without the instruction may behave differently from the probe. An analysis-only paper may be judged incremental.
10. **Time.** 2–3 weeks. 11. **Statistics.** Already tight on 73,589 steps. 12. **ACL fit.** Good for analysis or resources tracks.

**Assessment: the measurement half of the recommendation.**

## Recommendation

Combine **F as the backbone with C as the method**, with B's history axis included: measure what each step depends on, then show that budgeting by that profile beats random and agreement filtering. F is publishable on its own if C fails; C alone is risky; together they give one clear algorithmic contribution with a fallback. Details in `recommended_paper_proposal.md`.
