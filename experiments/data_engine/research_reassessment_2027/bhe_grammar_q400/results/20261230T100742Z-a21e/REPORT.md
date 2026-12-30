# Does BHE still improve agreement under an open grammar?

**Completed 30 December 2026 UTC** · Q400 · 8 paired seeds · 64,000 production replies · 5.3980 GPU-hours including technical runs

[One-page results](results.pdf) · [Vector figure](interaction.pdf) · [LaTeX table](interaction.tex) · [ACL draft](acl_draft.tex) · [Reproduction](../../README.md) · [Frozen protocol](../../protocol.md)

**The grammar attenuated the BHE advantage in both prompt families.** With both arms constrained, the estimated difference was positive on shortened histories and negative on extra-field histories. Neither residual difference established an improvement after multiplicity correction. Both intervals admit zero. Equivalence remains untested.

## Agreement with the demonstrated next action

S is the order-and-spacing Sham control. Z is Both, or bidirectional history editing (BHE). F is free greedy decoding and G uses the archived open grammar. T weights Q3, Q4 and Q5 equally. X weights Q6 and Q7 equally. Each prompt has 400 episodes per seed. Cells show matches / replies and percentages.

| Family | S–F | S–G | Z–F | Z–G |
|---|---:|---:|---:|---:|
| T | 5,269 / 9,600 (54.89%) | 5,623 / 9,600 (58.57%) | 5,667 / 9,600 (59.03%) | 5,671 / 9,600 (59.07%) |
| X | 2,941 / 6,400 (45.95%) | 3,887 / 6,400 (60.73%) | 3,833 / 6,400 (59.89%) | 3,835 / 6,400 (59.92%) |

Under F, BHE's paired advantages were +4.1458 points on T (95% interval +2.0334 to +6.2582) and +13.9375 on X (+10.1481 to +17.7269). The grammar raised Sham agreement by 3.6875 and 14.7813 points respectively. For BHE it added only 4 matches on T (+0.0417 points) and 2 on X (+0.0313 points).

### Four focal tests

ΔG measures Z minus S under grammar. Γ measures the change in that gap from F to G. All estimates and intervals below are percentage points. Intervals are unadjusted. Tests are two-sided paired Student tests on eight seeds with seven degrees of freedom. Holm correction covers just these four tests.

| Family | Effect | Mean | 95% t interval | Raw p | Holm p | Exact sign-flip p |
|---|---|---:|---:|---:|---:|---:|
| T | ΔG | +0.5000 | [−0.1525, +1.1525] | 0.112882 | 0.112882 | 0.1171875 |
| X | ΔG | −0.8125 | [−1.6485, +0.0235] | 0.055146 | 0.110291 | 0.0625 |
| T | Γ | −3.6458 | [−5.9395, −1.3521] | 0.00708813 | 0.0212644 | 0.0078125 |
| X | Γ | −14.7500 | [−18.5685, −10.9315] | 0.0000387424 | 0.000154970 | 0.0078125 |

| Family and effect | Positive / negative / tied | Leave-one-seed-out means | Crossed 95% interval |
|---|---:|---:|---:|
| T ΔG | 5 / 3 / 0 | [+0.3690, +0.6548] | [−0.8750, +1.9063] |
| X ΔG | 2 / 6 / 0 | [−1.0714, −0.6429] | [−2.0781, +0.4219] |
| T Γ | 0 / 8 / 0 | [−3.8929, −2.6905] | [−6.0521, −1.9685] |
| X Γ | 0 / 8 / 0 | [−15.6607, −13.7857] | [−18.9688, −10.8594] |

The primary intervals condition on Q400. The sensitivity analyses enumerate all 256 seed sign flips under sign symmetry and independently resample eight seeds and 400 whole episodes, preserving pairing and repeated prompts, for 10,000 shared percentile draws (PCG64 seed 20261230). No focal contrast was degenerate. Both interaction estimates were negative in every seed, including after leaving out seed 5119, which had a large T interaction. The wider crossed residual intervals reinforce the uncertainty about both directions.

| Seed | T ΔG | T Γ | X ΔG | X Γ |
|---|---:|---:|---:|---:|
| 5116 | +1.2500 | −2.6667 | −1.2500 | −12.1250 |
| 5117 | +1.1667 | −2.9167 | +0.2500 | −8.3750 |
| 5118 | +0.2500 | −1.9167 | −0.5000 | −13.1250 |
| 5119 | −0.1667 | −10.3333 | −2.0000 | −17.8750 |
| 5120 | −0.5833 | −3.5833 | −1.1250 | −16.8750 |
| 5121 | −0.2500 | −2.8333 | −1.3750 | −21.5000 |
| 5122 | +1.4167 | −2.5000 | +1.0000 | −18.2500 |
| 5123 | +0.9167 | −2.4167 | −1.5000 | −9.8750 |

[Group counts](counts.csv) · [Every seed and metric](seed_effects.csv) · [All contrasts](contrasts.csv) · [Focal tests](focal.csv) · [Crossed bootstrap](bootstrap.csv) · [Draws](bootstrap_draws.csv)

## Reliability and decisions

All 32,000 G replies were valid. Free decoding produced 2,167 invalid replies for Sham and 20 for BHE. On T the missing-field counts were 671 and 14. On X all 1,493 Sham and 5 BHE invalid replies had surplus fields. There were no truncations. Validity uses 1−I, with strict full-action agreement Y and valid disagreement W satisfying Y + I + W = 1. The normalized tap radius was 0.14. Filtering is reported separately.

| Family and arm | F invalid → G match | F invalid → G valid disagreement | F valid disagreement → G match | F match → G nonmatch |
|---|---:|---:|---:|---:|
| T Sham | 354 | 320 | 0 | 0 |
| T BHE | 4 | 11 | 0 | 0 |
| X Sham | 946 | 547 | 0 | 0 |
| X BHE | 2 | 3 | 0 | 0 |

Every match gained with grammar started as an invalid free reply. No previously valid reply changed match status. On X, the free reply after the archived surplus-key filter and the raw grammar reply had identical match indicators on every paired trial in both arms. This does not establish identical text. The transitions describe model outputs and do not identify a causal mechanism for choosing an action.

Under G on T, BHE won 361 and lost 313 paired comparisons against Sham. The declared operation changed on 428 trials, with 195 gains and 195 losses in operation agreement. Both arms matched 8,121 operations. Under G on X, BHE won 168 and lost 220. Operations changed on 228 trials, with 86 gains and 119 losses. BHE matched 5,409 operations against 5,442 for Sham. The residual full-action differences on Q3 through Q7 were −0.3125, +0.7500, +1.0625, −1.2188 and −0.4063 points. Both X prompts favor Sham descriptively. The focal test leaves uncertainty about a true disadvantage.

**Complementarity is weak at most.** On T the combined arm had the highest observed agreement, exceeding free BHE by four matches and constrained Sham by 48. This meets the protocol's descriptive criterion but offers little evidence of a reliable incremental decision benefit. On X, constrained BHE trailed constrained Sham by 52 matches. The two approaches overlapped substantially in the format errors they prevented. Grammar did remove the few residual invalid BHE replies in both families.

[Prompt totals](panel_totals.csv) · [All paired transitions](transitions.csv) · [Family transitions](transitions_family.csv) · [Operation breakdown](operation_breakdown.csv)

## Inference time and device use

Two assigned NVIDIA A100-SXM4-80GB devices ran all conditions with the pinned Qwen environment, BF16, SDPA, batch eight and no compilation or quantization. The migrated Kubernetes pod had different UUIDs from the archived allocation. We used only cards 0 and 1, preserving the live holders with temporary suspension, a watchdog and verified return. Cards 2 and 3 had unrelated work and were untouched. All five handoffs returned the original identities and CUDA contexts with positive utilization. No training, retries, checkpoint downloads or paid provisioning occurred. No scheduler balance in GPU-hours was exposed.

| Decoder | Warm replies/s per GPU | Tokens/s | Warm end-to-end replies/s | Median / p95 batch seconds | Peak allocated / reserved GiB |
|---|---:|---:|---:|---:|---:|
| F | 3.5501 | 64.23 | 3.5033 | 2.299 / 2.449 | 9.128 / 9.227 |
| G | 3.4349 | 62.55 | 3.3911 | 2.355 / 2.646 | 9.128 / 9.227 |

Each rate uses 31,744 warm replies in 3,968 batches per decoder. The first two batches of each sweep contributed outcomes but were excluded from warm timings. Synchronized generation includes CPU masking. Tokens include EOS and exclude padding. Batch completion additionally includes input preparation, transfer and decoding through record construction, excluding disk commit. These are batch times. Each worker retained one grammar cache across its assigned seeds. Grammar construction took 0.333–0.335 seconds per worker. Production recorded 726,072 callbacks for G and zero for F. The 141.45 warm seconds spent inside callbacks are included in G, not a complete attribution of overhead.

Charged time from handoff intent through return verification totaled **5.3980 GPU-hours**, comprising 0.0305 smoke, 0.1741 timing and 5.1935 production. The unscored pilots were separate. Production generation throughput was about 3.2% lower with G. Free BHE was fastest at 3.5764 replies/s and left 20 invalid replies out of 16,000. If observed schema validity is the priority, both G arms reached 100% here. If choosing between constrained arms, the evidence does not justify preferring BHE for higher agreement. Training expense, serving latency at other loads and deployment cost were outside the comparison.

[Profile](profile.md) · [Timing](timing.csv) · [Per-batch timing](batch_timing.csv) · [Initialization](initialization.csv) · [Receipts](receipts.csv)

## Reproduction and drift

All 16 rank-eight adapters at update 3000 matched the original inventory and training manifests. Parent fingerprints and launch records agreed. The worker compared 144 loaded tensors on every switch and tested S → Z → S without merging. All development flags were retained, with none triggered for these 16 adapters. The new runs used only the 2,000 selected b.eval records. Q6 metadata stayed verbatim and Q5 required event. The archived Q400 reference was hashed separately and joined only after sealing. All 16,000 matched four-way trials shared input signatures, batch membership, offsets, widths and devices. No discovery or pilot rows entered the production analysis.

The archived F trace was a separate audit reference. Rescoring all 32,000 archived replies reproduced the archived group counts. New F matched archived suffixes and decoded text on 26,987 trials (84.33%). Among the 5,013 differences, 4,558 retained the same tap operation and 332 changed the declared operation. There were 307 gained and 319 lost matches. New minus archived raw matches were −4 for T Sham, −3 for T BHE, +4 for X Sham and −9 for X BHE.

Selecting only Q3–Q7 changed every original batch's membership. Where both width and row position remained unchanged, 30 of 2,432 suffixes differed (1.23%). Where at least one changed, 4,983 of 29,568 differed (16.85%). The base, prompts, pixels, tokenizer, adapters, decoding precision and scoring hashes or settings checked out. The historical run evaluated immediately after fitting on other physical devices. The new run loaded the saved adapters on the migrated host. The pattern is consistent with numerical sensitivity to batch layout. It cannot isolate layout from other execution differences. No discrepant case was rerun or replaced. The four-cell comparison uses only contemporaneous predictions.

[Archived comparison](free_comparison.csv) · [Layout differences](drift.csv) · [Outcome changes](drift_outcomes.csv) · [Audit](audit.json) · [Adapters](adapters.json) · [Environment](environment.json) · [Provenance](provenance.json) · [Verification log](verification.log) · [Private artifact hashes](private_index.json)

This is an exploratory follow-up to an already analysed offline panel, conditional on one model family, grammar, prompt design and demonstrated action. Alternative valid GUI actions may exist. The study cannot establish semantic reasoning, online task completion or operational prevalence. It makes no equivalence claim. Earlier experiments and the manuscript remain unchanged.
