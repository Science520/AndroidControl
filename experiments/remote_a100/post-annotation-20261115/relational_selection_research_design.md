# Relational selection research — conditional design, not an executed experiment

## Observed foundation and current gate

Current development QA is blocked; there are no new Qwen results and no new training results. The historical sealed pilot is 19 groups/15 episodes, far too limited to establish the proposed training effect. Phase 7 execution is deferred until preceding gates pass. The following is a design proposal requested for review; no pool expansion, selector training or experimental comparison was launched.

The scientific hypothesis is that decision-relevant relationships among examples improve language-conditioned action learning under fixed budgets. This is untested. Distinguish gains caused by relation coverage from gains due to more screenshots, tokens, favorable labels or repetitions.

## Proposed pool and splits

Aim initially for 200–400 valid groups, conditional on available independent episodes, human QA and prospective power analysis; this is a collection target, not an achieved dataset or guaranteed adequate sample size. Track images, groups, episodes, applications, contrast relations, target visibility and action evidence independently. Collect all variants before applying selectors. Partition connected components of episode identity and duplicate-family links before selection; keep each group's four evaluation variants together. Never add the sealed pilot to development/training or mine its outcomes for selection features. Use a distinct selector-development set, training pool and untouched evaluation set.

Before committing collection size, preregister a smallest practically relevant change in relational metrics, an acceptable uncertainty width, primary comparisons, multiplicity control and desired power. Estimate episode-level outcome variance/correlation using an independent feasibility set, then simulate paired selector comparisons under plausible effect/correlation ranges. State assumptions and sensitivity; do not claim 200–400 groups is powered without this analysis. Independent episodes, not the raw number of paraphrases, determine useful replication.

## Selector arms to preregister

| Arm | Proposed selection information | Confound to control |
|---|---|---|
| Random | Random feasible selection under the same constraints | Same candidate eligibility and compute budget |
| Quality | Predeclared prediction-independent human/source QA scores | Annotation effort and label leakage |
| Difficulty | Frozen reference model scores on training-pool examples only | Do not exploit test/pilot outcomes; account for scoring compute |
| Embedding diversity | Frozen encoder/representation, normalization and diversity criterion | No test-dependent encoder tuning; equal per-image constraints |
| Weasel | Pending exact paper/repository/version specification | Name alone does not define an implementable reproducible baseline |
| Pair-preserving | Retain specified intent or paraphrase relations as a selection unit | Pair type and cardinality fixed in advance |
| Relational utility | Proposed score for useful contrast coverage and complementary examples, penalizing redundancy | Formula, weights and any training fixed using selector-development data only |

Weasel is intentionally unresolved: identify the intended source/implementation before defining this arm. Do not relabel another algorithm as Weasel or fabricate a reference. For the proposed method, separately ablate relation information, ordinary quality weighting and diversity penalties so any observed effect can be attributed more narrowly.

## Exact-budget feasibility and a new candidate-pool design

The current four-variant design has a real limitation, already encoded in experiments/pilot_20/learning.py: if a selected screenshot contributes all four unique variants and all arms must have the same per-screenshot exposure, every arm is forced to use the same four variants on those images. That leaves no nontrivial example-selection contrast. Repeating unrelated examples or reporting only matched total image counts does not solve per-image exposure mismatch.

Propose a new overcomplete pool per screenshot: more than four independently validated instructions, multiple intent contrasts and multiple legitimate paraphrases per intent, with clear relation labels. Preassign the same screenshot multiset and exposure quota k to every arm, where k is smaller than the eligible instruction count for each screenshot. Every selector then chooses different instruction subsets under identical image quotas. Evaluate on held-out episodes with independently authored relational quartets. This tests within-screenshot relational selection; it does not claim an effect of choosing different images. A separate image-selection experiment would change the estimand and require separately declared exposure controls.

Measure actual nonpadding training tokens using the pinned tokenizer/processor, including image tokens and all instruction/response tokens. Use a feasibility solver before training to enforce equal per-image occurrence counts, total nonpadding tokens, optimizer steps, update schedule and loss-token accounting across arms. Do not count padding as equal information or truncate semantics merely to reach a token budget. Overcomplete text alternatives may help feasibility but do not guarantee exact equality. If no feasible solution exists, expand the pool or redesign the quotas and preregister the new design; do not silently relax constraints or report a matched comparison. Restrict all selectors, including random, to the same feasible domain and report the resulting estimand.

## Training and analysis proposal

Use identical initial model/adapter hashes, architecture, optimizer, learning rate schedule, precision, batching and cumulative update schedule across arms. Save selected IDs and full exposure/token ledgers before training. Use matched seeds across arms; initially plan at least three seeds, then choose the final number using the prospective power/variance analysis. Do not treat repeated seeds as independent test episodes. Log per-epoch progress and resumable checkpoints in tmux; never reclaim Pancancer GPUs by killing or suspending jobs.

Primary outcome should be a preregistered relational metric such as group joint correctness or intent-switch joint correctness; retain target hit rate and invalid-action rate as secondary safeguards. Compare paired arm differences on the same held-out episode components; bootstrap at episode level and separately report variation across training seeds, applications and contrasts. Preregister multiplicity treatment for the many baseline comparisons and present effect sizes with uncertainty, not only rankings. Distinguish visual-box scores from independently verified functional-region scores. No strong claim of improved learning is justified until matching constraints, dataset independence, sufficient episode coverage and uncertainty checks all pass.

All statements in this design section are recommendations/hypotheses. No selector performance, power, expanded dataset size or training improvement has been observed in this run.
