# Coverage factorial on Q

## Interpretation after independent rescoring

All 50 adapters remained in the Q comparison. Full is complete training, deletion reuses v7 Mix, and Both mixes insertion and deletion at the record level. All percentages are conditional on the observed episodes.

| Training | H agreement / 5,700 | T omissions / 8,550 | Familiar surplus / 5,700 | New names / 2,850 | Plausible extras / 2,850 |
|---|---:|---:|---:|---:|---:|
| Full | 3,544 | 1,324 | 1,684 | 642 | 421 |
| Deletion | 3,600 | 0 | 1,487 | 560 | 385 |
| Insertion | 3,589 | 754 | 0 | 0 | 6 |
| Both | 3,595 | 0 | 0 | 1 | 10 |
| Sham | 3,583 | 635 | 1,000 | 394 | 341 |

The strongest observation is the combination of low missing and surplus error counts under Both. Sham, which changes only order and whitespace, lowered omission by 52.0% relative to Full. The paired change excluded zero. This triggers the prespecified restriction on corruption-specific attribution. The interval for Sham minus half of Full crosses zero. The trigger does not prove a population reduction above 50%.

The supported directions are 1a and 1c. The reverse-direction test 1b is inconclusive. Both met the two held-out surplus criteria. Partial deletion yielded 4/2,300 control errors across two seeds. It is uninformative under the locked rule. Function notation did not survive adjustment. False coverage and transfer flags indicate unmet requirements. There is no inference of zero effect. The deletion threshold describes the observed rate only. The R comparisons establish agreement in direction for two conditions, with different historical batches.

All three preservation comparisons cleared −1.25 pp under both seed and template intervals. Template intervals cross zero. The data do not establish a gain across templates. Full 5107, deletion 5109, and insertion 5109 and 5110 scored 17/32 on the development check. Insertion 5111 scored 16/32. All five missed the 18-agreement threshold alone. Validity and click thresholds were 31/32 and 30% of 22 click references.

Exploratory comparisons added after examining C are in exploratory8.csv. Both minus Sham was −7.43 pp [−10.40, −4.45] for T omission, −17.54 pp [−22.30, −12.79] for familiar surplus and +0.21 pp [−0.33, 0.75] for H agreement. These unadjusted estimates cannot change the locked outcomes.

All estimates are conditional on 285 in-domain AndroidControl episodes except where indicated. Seed intervals are paired and two-sided.


## Partial deletion

Control omissions in 2/10 seeds at 0.174% on 230 eligible screens. Informative under the locked rule = False. Ratios condition on a nonzero denominator in paired seed resampling.

## Locked contrasts

- 1a -24.49 pp [-29.94, -19.04], p=3.1342e-06, sign=0.0019531, Holm=9.4026e-06. Direction negative.
- 1b +1.82 pp [-1.93, 5.58], p=0.30074, sign=0.33594, Holm=0.30074. Direction inconclusive.
- 1c +11.32 pp [6.34, 16.29], p=0.00060897, sign=0.0019531, Holm=0.0012179. Direction positive.
- 2_Q8 -11.23 pp [-14.16, -8.29], p=1.1769e-05, sign=0.0019531, Holm=3.5307e-05. Direction negative.
- 2_Q9 -7.04 pp [-8.30, -5.77], p=5.0128e-07, sign=0.0019531, Holm=2.0051e-06. Direction negative.
- 2_Q10 -0.04 pp [-0.11, 0.02], p=0.16785, sign=0.5, Holm=0.16785. Direction uninformative.
- 2_Q11 -0.33 pp [-0.64, -0.03], p=0.035091, sign=0.03125, Holm=0.070183. Direction inconclusive.
- 3_insertion +0.79 pp [0.15, 1.43], p=0.02113, sign=0.011719. Template interval [-0.18, 1.77]. Preservation pass.
- 3_both +0.89 pp [0.25, 1.54], p=0.012373, sign=0.021484. Template interval [-0.18, 2.01]. Preservation pass.
- 3_sham +0.68 pp [0.07, 1.30], p=0.033823, sign=0.046875. Template interval [-0.34, 1.73]. Preservation pass.
- Sham change del -8.06 pp [-12.35, -3.77], p=0.0021473, sign=0.0039062.
- Sham change ins -12.00 pp [-15.44, -8.56], p=2.496e-05, sign=0.0019531.

## Secondary panels

The app proxy identifies 25 screens with no training app match. Unknown apps are excluded from this slice. The legacy R controls use v7 batches. Only the two stated conditions are compared.
- Q3 M, insertion minus complete on Q and R, -10.81 and -12.60 pp, consistent.
- Q3 M, both minus complete on Q and R, -25.16 and -32.89 pp, consistent.
- Q3 M, sham minus complete on Q and R, -10.88 and -13.39 pp, consistent.
- Q3 M, deletion minus complete on Q and R, -25.16 and -32.96 pp, consistent.
- Q7 extra, insertion minus complete on Q and R, -34.60 and -19.93 pp, consistent.
- Q7 extra, both minus complete on Q and R, -34.60 and -19.93 pp, consistent.
- Q7 extra, sham minus complete on Q and R, -15.37 and -9.57 pp, consistent.
- Q7 extra, deletion minus complete on Q and R, -3.89 and -1.99 pp, consistent.

Family 1 uses the trained corruption contrasts. Family 2 reports each held-out error minus half its control. A nonsignificant test does not establish absence of transfer. The preservation rule uses the lower confidence endpoint, independently of a two-sided test against zero.

{
  "partial_informative": false,
  "1a": "negative",
  "1b": "inconclusive",
  "1c": "positive",
  "2_Q8": "negative",
  "2_Q9": "negative",
  "2_Q10": "uninformative",
  "2_Q11": "inconclusive",
  "3_insertion": "pass",
  "3_both": "pass",
  "3_sham": "pass",
  "sham_confounded": true,
  "coverage": false,
  "transfer": false,
  "dose_sensitive": false,
  "control_omits": true,
  "deletion_at_most_one_percent": true,
  "failed_capabilities": 5,
  "preservation": true
}
Generic augmentation confounds interpretation. No corruption-specific attribution.
