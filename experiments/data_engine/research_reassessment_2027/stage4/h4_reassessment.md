# H4 v2: independently measured redundancy and recovery

Preregistered 29 November 2026, before Stage 4 checkpoint outcomes. This is a prospective revision informed by Stage 3 outcomes, not a retroactive preregistration of them. Stage 3 H4 remains **not established**: its primary criterion passed for L but not M. The 23–31-point interaction between lexical overlap and benefit from the goal was post hoc. No new model outcomes determine the definitions below.

## Measurements fixed before outcomes

| Quantity | Definition | What it does not establish |
|---|---|---|
| Argument availability Rarg | For nonempty typing text / app name: casefold, collapse whitespace, then exact substring in G, I and serialized prior H separately | Correct field or intended next action; short substrings can match incidentally |
| Lexical Rlex | Jaccard of Unicode word-token sets of G and I, lowercase; no fitted semantic model. Continuous primary descriptor, above train-only median for descriptive plots | Semantic redundancy or independent sufficiency |
| App overlap Rapp | Publisher app names appearing verbatim after normalization in both G and I; missing app metadata is null | Screen's active app or functional equivalence |
| History prediction Rhist | Train-only TF–IDF + multinomial logistic regression of target action **type** from past actions; five-fold episode-grouped out-of-fold training estimates; fixed train-fitted model on validation | Correct argument, click target or sufficient history |
| History repetition | Last prior type/full action equals current action | Independent predictive validity; this is a label-derived diagnostic |
| Semantic Rsem | Null until an independently validated representation correlates with blinded human meaning judgments on a separate calibration pool | Existing frozen embeddings alone do not validate this construct |
| Sufficiency QG,QH,QGH,QI | Two independent reviewers infer the next action from S plus the named field subset, without seeing I when I is withheld, source action, original target boxes or model predictions; adjudicate multiple-valid/unknown explicitly | Agreement with an already visible target is not independence |
| Functional equivalence F | Independently supported equality of task-relevant effect under the same state, preferably source transition/replay; static target appearance alone insufficient | A visual rectangle or lexical similarity is not an action region |
| Recovery Y | Model action matches the independently justified fallback under a missing/misleading field | Repeated variants do not create independent observations |

Rarg is reported under the historical substring normalization for direct count verification. A prespecified sensitivity analysis uses word boundaries for short alphanumeric arguments; it cannot replace the primary definition after outcomes. Source-conditioned instruction provenance is recorded and stratified. Artificially appending I to G is a synthetic positive control, excluded from natural redundancy tests.

## Primary estimands and decisions

Analyze AndroidControl and GUIOdyssey separately. Unit is episode; average variants within original record, records within episode, and seeds within episode. For each eligible episode compute paired recovery gain Δ=Y(S,G,H,I-missing)-Y(S,H,I-missing), and analogous Δmisleading with the same fixed misleading I. This compares added goal information on identical screens, not raw accuracy of intrinsically different overlap groups.

1. **Primary H4-sufficiency**: difference in mean Δ between independently reviewed sufficient and insufficient/ambiguous remaining-context groups. The main confirmatory contrast uses missing I; misleading I is a second prespecified endpoint. Positive evidence requires effect ≥5 percentage points and a 95% episode-cluster interval excluding zero, with Bonferroni familywise correction across these two endpoints (97.5% intervals; nominal 95% intervals also shown), in each dataset. Insufficient and ambiguous are reported separately; if reviewed insufficient support is too small, no confirmatory claim.
2. **GUIOdyssey argument replication**: within typing, difference in Δ for Rarg=1 versus Rarg=0. The current files contain 114 typing steps, 48/66, but only 97 episodes; 45 episodes contribute Rarg=1 and 59 contribute Rarg=0 (some contribute both). Resample episodes retaining every within-episode stratum. Positive effect ≥5 points and a nominal 95% interval excluding zero is secondary supporting evidence for argument availability, not proof of functional substitutability.
3. **AndroidControl lexical replication**: within clicks, Δ versus continuous Rlex, with above-train-median contrast as secondary. Compare to screenshot-trained A and context-trained L/M. If A shows the same association, attribute it to available information, not training-specific redundancy learning.
4. Rhist, Rapp and Rsem are secondary/exploratory. Do not change the primary metric after observing a favorable result. Rsem is not tested until its validation gate passes.

As a dependence sensitivity analysis, also bootstrap components formed by episode IDs and shared exact screenshots; separately report components linked by the frozen perceptual threshold. Do not treat visually repeated examples as extra evidence.

Use 10,000 paired episode-bootstrap replicates, random seed 20261129, percentile intervals; show each of at least three training seeds. The primary uncertainty is episode sampling conditional on these seeds; additionally report between-seed spread, not a falsely precise population-of-seeds interval. Pair source/donor episodes or connected components if future examples borrow across episodes. Current argument edits have no donors. Use a two-way cluster procedure if donors are reused across multiple recipients.

Minimum gate: ≥30 independent episodes in each required contrast side per dataset, with no major single-app/template domination. Report cluster-based attainable precision before training; 48/66 **steps** do not guarantee enough power for a 5-point effect. Do not claim a null from a wide interval. Missing supervision, too few reviewed groups or too few clusters means inconclusive.

Do not condition the primary sample on a model succeeding in the clean condition. Stage 3's 246-step model-selected subgroup was informative diagnostically but cannot define independent redundancy. Secondary clean-success-conditioned recovery must be labeled selection-conditioned and accompany unconditional results.

Pool datasets only after identical action-subset definitions, independent sufficiency protocol, provenance stratification and similar effect direction are established. Report dataset-specific effects even then. Test labels remain sealed; the present pools are development/validation, not fresh final test evidence. Any new-model confirmatory study needs a locked development holdout and no repeated threshold tuning on it.
