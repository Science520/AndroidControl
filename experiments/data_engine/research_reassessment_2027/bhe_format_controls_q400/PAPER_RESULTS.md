# Format controls on Q400

**Conclusion.** On the same screens, how prior actions were serialized changed missing and surplus fields. BHE narrowed both prespecified error gaps. Its gain in strict agreement was largest for inline status and disappeared after surplus filtering. The data do not establish improved operation choice or a benefit from naming prior taps.

This is an exploratory follow-up on a previously examined adaptation panel. Each of eight parents contributes equally. S is the order/spacing Sham arm and Z is Both (BHE). All P1 rows use fresh greedy decoding. Y denotes strict full-action agreement with the demonstrated next action, A operation agreement, I invalidity, M omission and E surplus. The [paper index](PAPER_INDEX.md) links each source. The tabular [standalone summary](paper_summary.json) uses counts and percentage points.

## P0 · Archived evidence

The retrospective reconstruction used 57,600 v9 rows (Q1–Q9), 64,000 Grammar study rows (Q3–Q7, F and G) and 1,312 named transfer rows (R and N). The 32,000 historical F references match v9 and add zero observations. All 12,464 historical Q rows on the selected 41 are provided, including 2,624 Q4/Q7 Grammar-study rows. The 41 cases were matched on frozen episode, step, image, pixel and prompt provenance before subsetting. The original 400 differ from the 41 in tap composition. Of 97, 175, 89 and 39 histories with zero through three taps, respectively, 0, 38, 3 and 0 passed.

### Invalid Sham replies under free decoding

| Run and prompt | 400 | 41 eligible | 359 remaining | 303 with taps | 262 other tap histories |
|---|---:|---:|---:|---:|---:|
| v9 Q4 | 150/3200 | 10/328 | 140/2872 | 150/2424 | 140/2096 |
| v9 Q7 | 833/3200 | 74/328 | 759/2872 | 687/2424 | 613/2096 |
| Grammar Q4 | 155/3200 | 11/328 | 144/2872 | 155/2424 | 144/2096 |
| Grammar Q7 | 829/3200 | 70/328 | 759/2872 | 680/2424 | 610/2096 |
| P1 Q4 | 153/3200 | 11/328 | 142/2872 | 153/2424 | 142/2096 |
| P1 IN | 842/3200 | 72/328 | 770/2872 | 696/2424 | 624/2096 |

The disjoint 41 versus 262 differences in the Grammar free run were −3.52 pp for Q4 and −7.76 for Q7. The crossed intervals were [−8.64, 2.90] and [−18.32, 2.74]. P1 repeated these differences at −3.42 [−8.59, 3.04] and −7.82 [−18.79, 3.05]. The selected subset has lower observed Sham error rates. Selection alone cannot account for the absence of errors under R/N because the same episodes still produced invalid Q4 and IN replies under joint batching. Population-level selection effects remain uncertain.

In the earlier R/N study, Sham changed from 197 to 192 matches and BHE from 196 to 198 per 328. All replies were valid. The difference in changes was +2.13 pp [−1.21, 5.48], original Holm p=.351. The [matched report](../bhe_history_transfer_q400/results/20261230T160011Z-c8d4/paper_export/acl_matched_subset_results.md) separates runs and both decoding methods. The empirical overlap on matched Sham-free Q7 failures was 43 joint match repairs, eight BHE-only, two grammar-only and 119 neither. All 12,800 Grammar X-arm comparisons of filtered F versus raw G had identical Y indicators.

## P1 · New inference

A technical run of 272 replies was excluded. Production generated, sealed, scored and exported exactly 35,952 replies in 4,672 batches. R, Q4, IN and OUT each contributed 6,400, TJ and TP 4,848 each and N 656. There were 20,797 strict matches, 14,026 valid disagreements, 1,129 invalids and zero caps. All three v9 scoring paths agreed on their common indicators. The tap radius was 0.14 inclusive. No reply was retried or removed. The three disjoint groups were batched separately with a joint width across formats and both arms. No width exceeded 781 before generation.

### Four focal tests

Contrasts use percentage points. Positive L means more omissions in tap-only JSON than bare operation text. Positive K means more surplus with status inside the command. Positive interactions mean attenuation under BHE. Intervals are unadjusted. Holm covers all four two-sided tests over eight paired parents, df 7. Crossed intervals use 10,000 independent parent and stratified episode resamples shared across paired cells.

| Test | Estimate | Seed 95% | Crossed 95% | Raw p | Holm p | +/−/tie |
|---|---:|---:|---:|---:|---:|---:|
| L, Sham | 4.08 | [1.98, 6.19] | [2.02, 6.60] | .002494 | .004988 | 8/0/0 |
| L, Sham − BHE | 3.96 | [1.76, 6.16] | [1.94, 6.48] | .003783 | .004988 | 8/0/0 |
| K, Sham | 26.31 | [17.47, 35.15] | [18.69, 33.91] | .000205 | .000819 | 8/0/0 |
| K, Sham − BHE | 26.25 | [17.40, 35.10] | [18.62, 33.84] | .000208 | .000819 | 8/0/0 |

Every exact sign-flip sensitivity probability was 2/256 under independent sign symmetry. All leave-one-out estimates retained their sign. The [focal table](results/20261231T042431Z-1d1f/focal.csv) provides all eight differences and exclusions. Each estimate below is descriptive. No equivalence test was performed.

### P1a · Tap notation and scope

Each entry is S / Z, with 2,424 trials per arm on 303 histories. M, I and Y are counts. A is a percentage.

| History | M | I | A (%) | Y | Y (%) |
|---|---:|---:|---:|---:|---:|
| R | 0 / 0 | 0 / 0 | 87.17 / 86.55 | 1497 / 1476 | 61.76 / 60.89 |
| Q4 | 153 / 4 | 153 / 4 | 86.10 / 85.81 | 1367 / 1446 | 56.39 / 59.65 |
| TJ | 108 / 3 | 111 / 4 | 86.88 / 86.26 | 1401 / 1459 | 57.80 / 60.19 |
| TP | 9 / 0 | 11 / 2 | 84.90 / 84.90 | 1410 / 1424 | 58.17 / 58.75 |

M fell from 4.46% to 0.12% on TJ and from 0.37% to zero on TP across arms. BHE's TJ minus TP gap was +0.12 pp [−0.08, 0.33]. BHE improved TJ strict agreement by 2.39 pp [0.71, 4.08], with a crossed interval of [0.29, 4.66]. Its TJ operation gap was −0.62 [−1.45, 0.21]. Of 111 invalid TJ Sham replies, 108 became valid but only 49 became matches. The BHE agreement change on TP was +0.58 [−0.62, 1.77]. The Sham TJ minus TP strict difference itself was −0.37 [−1.88, 1.14] despite the omission gap. A format effect need not translate into the same change in strict agreement.

On the 41, strict S / Z matches out of 328 were R 195 / 195, Q4 182 / 192, TJ 177 / 187, TP 189 / 184 and N 195 / 197. Corresponding invalid counts were 0 / 0, 11 / 1, 3 / 0, 0 / 0 and 0 / 0. R and N again had zero invalid replies. The new N minus R change was 0.00 pp for Sham and +0.61 for BHE. BHE minus Sham in that change was +0.61 [−1.50, 2.72] with a crossed interval [−4.88, 5.79]. N changed both brackets and semantic information relative to TP. TJ to N additionally changes notation. Q4 removes arguments from non-taps as well. TJ and TP preserve them and differ by 4.65 tokens on average on 303 screens. Of 303 Q4/TJ pairs, 168 had identical inputs. All 2,688 paired outputs on those inputs matched exactly. These duplicates provide no independent evidence.

### P1b · Synthetic metadata

Each entry is S / Z, out of 3,200 trials per arm. Every invalid here had surplus fields. There were zero missing arguments and zero unknown status parses in these cells.

| Format | E | Exact status key | A | Y | Filtered Y |
|---|---:|---:|---:|---:|---:|
| R | 0 / 0 | 0 / 0 | 2724 / 2707 | 1951 / 1934 | 1951 / 1934 |
| IN | 842 / 2 | 775 / 2 | 2723 / 2713 | 1397 / 1932 | 1939 / 1933 |
| OUT | 0 / 0 | 0 / 0 | 2702 / 2680 | 1918 / 1888 | 1918 / 1888 |

The inline excess fell from 26.31% to 0.06%, with both separate-line cells at zero. BHE's gap was +0.06 pp [−0.03, 0.16]. The exact status key appeared in 24.22% of inline Sham replies and 0.06% for BHE. The parser ignores mentions inside a text argument. Eight unknown parses occurred across TJ and TP and were retained. The original R, IN and OUT inputs averaged 656.35, 664.48 and 668.55 tokens. OUT changes object attachment and adds a line, with the same synthetic metadata on all 813 events.

Strict agreement under IN rose by 16.72 pp [11.77, 21.67] from 43.66% to 60.38%. There were 610 gains and 75 losses. After filtering, the change was −0.19 [−1.37, 1.00]. Operation agreement changed by −0.31 [−0.81, 0.18]. On OUT, BHE scored 59.00% versus Sham 59.94%, a −0.94 pp gap [−1.52, −0.36], crossed [−2.25, 0.34]. The OUT difference includes 81 gains and 111 losses. Replay agreement was 60.97% / 60.44%. A valid interface can leave little room for BHE to repair formatting.

## Execution, deviations and scope

- The frozen public design is dated 04:31:38 UTC on 31 December 2026. A preflight serialization comparison initially failed on JSON array and key types. It was corrected before any handoff. All old seals, adapter hashes and archived reference totals passed. The 32 development examples per continuation did not enter the grid.
- Two CPU table-building attempts stopped before producing P1 contrast tables. The original loop requested a 359-screen comparison for TJ and TP even though they have no replies for 97 no-tap histories. A preliminary guard then incorrectly looked up an interaction as an arm. The final [domain correction](analysis_domain.py) explicitly checks both arms and skips exactly those undefined 359-screen comparisons. It preserves the [frozen analysis](analysis.py), every defined cell, all four tests and the resampling scheme. No template changes, additional inference, outcome-based exclusions or rerolls occurred.
- Four A100 workers completed two parents each. Smoke used 0.04088 GPU-hours and production 3.07186, totaling 3.11274 through return. Production averaged 3.386 replies per generation second per GPU, with 9.144 GiB peak allocated. All five supervised returns passed, including the smoke handoff. The four production workers restored six original holder processes. Production spans had one zero-utilization sample in 10,721 one-second readings. Initialization, smoke and other overhead add further zero readings. No uninterrupted utilization claim is made.
- Across historical versus fresh anchors, generated suffixes changed in 99/656 R, 99/656 N, 1,138/6,400 Q4 and 1,171/6,400 Q7/IN comparisons. The runs used different batch layouts. These counts do not imply as many changes in agreement. See [cross-run estimates](results/20261231T042431Z-1d1f/cross_run_changes.csv) and [transition counts](results/20261231T042431Z-1d1f/transitions.csv).
- Histories are reconstructed. No verified execution outcome was available for any of 470 previous taps. Synthetic placement measures neither live feedback nor online task success. The panel, model family and reviewed questions were previously examined. Findings are exploratory and specific to the tested prompts. The [claims checklist](CLAIMS.md) distinguishes interface evidence, history roles and grammar overlap.
