# Independent post-run audit of AndroidControl v6 for ACL

Act as a skeptical ACL reviewer and statistical reproducibility auditor. The v6 run has closed. Review the completed study, including evidence that might change your earlier assessment. Write your conclusions in Chinese and proposed manuscript wording in English.

## Scope and provenance

Use the current main branch of Science520/AndroidControl. Record the commit, UTC time and access level. The study directory is experiments/data_engine/research_reassessment_2027/history_acl_v6. The pre-completion code snapshot is 90d91dc2. Review v4, v5 and v6 as one linked research program. Separate the reused N screens, development C, new R episodes and the earlier AndroidWorld pilot.

Work read-only on CPU. Do not launch jobs, touch GPU holders, change tracked files, access sealed tests, send private data externally or upload any raw examples. Use a new private scratch directory for your own calculations. If reviewing only GitHub, identify checks that require server access. Never imply those checks passed based solely on an existing report.

## Independent sequence

1. Start with LOCK.md, manifest.json, prepare.py, worker4.py, parse.py and analyze.py. If the earlier design_only_verdict.md is available under private/reviews/claude-v6-90d91dc2/v6audit, preserve it as the prior opinion. Write down the estimands, decision rules and likely confounds before consulting the conclusions. Identify any deviation from the local lock. Distinguish local timestamps from independently established preregistration.
2. From rates.csv and gates.csv, independently reconstruct the 12 primary contrasts, per-seed differences, leave-one-out ranges, two-sided paired t intervals, exact sign flips, Holm adjustment and all capability and transfer decisions. Preserve both schedules within each seed. Check denominators and zero-variance handling. Then compare against primary.csv, contrasts.csv, decision.json and audit_seeds.csv. Explain any disagreement.
3. With server access, check the driver exit, lease and recovery evidence, actual budget, token-to-prompt binding, EOS and contract parsing, exposure alignment, fork identities and step-3000 drift. Verify failure, missing and excluded cases. Recompute the per-example transition counts from privately held outputs where possible. Report aggregates only. Public reviewers can check arithmetic but should flag inaccessible evidence.
4. Read the complete English paper in paper/main.pdf and the LaTeX sources. Only after your independent reconstruction, consult FINAL.md, POSTRUN_AUDIT.md, audit_final_stats.py, audit_final_raw.py and audit_transitions.csv. Test the audit itself for shared assumptions or implementation errors.

## Questions that matter for publication

- A. Does holding the requested field at event distinguish equality from a lexical main effect of the history key? Derive the smallest counterbalanced contrast that would separate them. Evaluate both omissions and wrong fields.
- B. Do both type-only training arms hit the same floor? Test whether a parser artifact, invalid output, change of action type or argument-free shortcut could explain it. Distinguish the joint intervention against full-record training from the direct match versus mismatch comparison. Separate generalization to an unseen field, an unseen format, and the untested combination. Check the failed gates by seed and form, the practical margins, and the minimum achievable exact p. Do not change the family of tests after seeing results.
- For each training arm, trace control omissions to agreement, valid disagreement, wrong key and other errors. Distinguish these conditional flows from net accuracy changes. Compare full and compressed inputs for possible regressions. Give the strongest defensible interpretation of an apparent repair if the prespecified rule fails.
- C. Does the effect recur under length standardization and resampling by task template and app set? Which population is supported by the selection of R? Which adapters were actually tested there?
- Revisit the claim that a donor-adjusted specificity statistic has a fixed ceiling. Derive a bound or counterexample with a clearly stated set of fixed quantities. Explain what high type overlap, conditioning on model declarations, and alternative intent proxies do to causal interpretation.
- Check the separate online pilot for competing termination causes, order-dependent missingness and differences between seeds. Assess whether it informs the new intervention.
- Check novelty against primary sources, including CoCo-Agent, Action-Space Shaping, cross-interface consistency training and Feedback That Backfires (arXiv:2608.23651). Cite directly supporting passages or tables. Distinguish action selection from argument completion and identify the strongest rival explanation.

## Deliverables

Give a numerical reconciliation table, a ranked issue list with file and line references, and a verdict for ACL long, short and Findings separately. Include the strongest argument against your verdict. State which prior opinions you would change and why. Provide an English title, a 150–200 word abstract, replacement paragraphs for unsupported claims and a single decisive next experiment with estimand, falsification criterion, minimum controls, power assumptions and approximate cost. Do not run the proposal. If evidence is insufficient, say exactly what would resolve it.
