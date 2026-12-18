# Two model-assisted ARR passes

Using the [ARR form](https://aclrollingreview.org/reviewform). Internal critical passes only. No independent human review.

## Pass one, rejection case on the first PDF

**Summary.** A controlled two-pass LoRA schedule changes history-answer alignment. A large diagonal penalty appears under the trained wording. The primary training contrast is close to zero.

**Strongest objection.** A simpler model learns two local continuation distributions. A nearby field selects which abbreviated example to continue. The paraphrase changes both the position of that field and its suffix, so the model could be sensitive to token context without misunderstanding an instruction. Training never teaches completion of abbreviated records. Complete examples have an omission floor. The subtraction adds little beyond the crossover on abbreviated prompts. Increasing the coupling fraction also changes sequences of training words in time. A narrow episode interval around three matched triplets is poor grounds for dismissing learning. One seed moves nearly five points, another about minus four.

**Overlap and impact.** Le already measures prompt-by-schema interactions. Lee et al. and Action-Space Shaping question name invariance. FormatMix and CIPR test training interventions. Historical results alone look like another illustration. A nonzero secondary contrast under one paraphrase with more wrong contracts and a null primary does not justify a general account of imitation. Neither a costly wrong action nor a live benefit was observed.

**Strengths.** Holding each supervised target fixed is unusually clean. The counterexample of genuine logs beating donors but losing to omission and the mismatch flow make evaluation decisions tangible.

**Pre-revision judgment.** Soundness 3, excitement 3, overall 2.5 (borderline). No ethics flag for offline scoring, unresolved data rights. Reproducibility partial. Retain an evaluation claim, concrete instruction example, visible negative primary, sensitivity to seeds and a less ambitious interpretation.

## Pass two, technical and editorial audit

- Soundness. Nine training exposure streams verified against schedules and initialization hashes. One bad click removed from all new fits. Empty logs excluded from pairing. Fixed seed and step matches do not imply deterministic hardware. All gates preceded opening. All 153,912 evaluation replies independently reconstructed from IDs. One cap counted as invalid. The supplementary association failure is recorded in INCIDENT.md.
- Statistics. Preserve unadjusted primary, two adjusted secondaries, descriptive controls and post hoc wording difference. Both simple signs must accompany K. App combination clustering does not resolve dependence from overlapping component apps. Restriction to 505 N reference cases is independent of output. Distinguish within-episode and across-seed uncertainty.
- Scope. One base family, two English instructions and two short words. A position-sensitive continuation model is a rival. No cognition, broad generalization, semantic equivalence certification or priority claim. E is reused. The original joint sign test remains negative.
- Reproduction and privacy. Check displays against CSVs and resampling support. Remove non-anonymous paths and private data from the supplement. The public short draft is a linkage risk. Exact private replay requires data rights and original manifests. Human citation verification remains necessary, especially recent arXiv postings.
- Judgment. Soundness 3.5 for conditional claims, excitement 3.5, overall 3.5 as a candidate for human review. Downgrade if a matched exposure check fails, earlier work already tests this joint schedule, or human checks find material mapping errors. The author checklist is unsigned.

## Revisions

Focused the title on the instruction boundary. Explained the failed historical criterion, the response categories and heterogeneity by seed. Added a concrete contract failure, a rival continuation account, the exact prompts, budget and fit diagnostics. Clarified uncertainty markers. No change to experiments, endpoint definitions or tests following review.
