# Coverage study closeout

B used the reused R panel. C tested 285 AndroidControl screens, with 230 eligible for partial deletion. Only C on Q determines the three prospective families. All outcomes are offline.

# Stage B on reused panel R
All contrasts below were fixed before this exploratory evaluation. Intervals pair ten seeds. Zero-count bounds assume independent replies and do not account for repeated screens.

- B1 M, mixed 0/2720, reference upper 95% 0.110%, complete 0/2720, change +0.00 pp [0.00, 0.00], p=1, sign=1.
- B2 M, mixed 0/2770, reference upper 95% 0.108%, complete 14/2770, change -0.51 pp [-1.04, 0.03], p=0.060694, sign=0.125.
- B4 extra, mixed 271/2770, reference upper 95% 10.762%, complete 290/2770, change -0.69 pp [-1.81, 0.44], p=0.20125, sign=0.23438.
- B5 extra, mixed 186/2770, reference upper 95% 7.550%, complete 178/2770, change +0.29 pp [-1.05, 1.63], p=0.6384, sign=0.74219.
- B3 complete agreement versus earlier H cells, -0.85 pp [-1.54, -0.16], p=0.020892, sign=0.027344.
- B3 complete agreement versus earlier matched cells, -0.65 pp [-1.54, 0.24], p=0.13413, sign=0.15625.
- B3 type agreement versus earlier H cells, +0.37 pp [-0.76, 1.49], p=0.48043, sign=0.49219.
- B3 type agreement versus earlier matched cells, +0.43 pp [-0.78, 1.64], p=0.43891, sign=0.47266.
- B3 mixed agreement versus earlier H cells, +0.02 pp [-1.04, 1.09], p=0.96038, sign=0.96094.
- B3 mixed agreement versus earlier matched cells, +0.07 pp [-1.36, 1.50], p=0.91152, sign=0.94922.
- Finite grammar M rate 0.00%, baseline minus v7 mixed +0.00 pp [0.00, 0.00], p=1, sign=1.
- Finite grammar Y rate 27.37%, baseline minus v7 mixed -6.18 pp [-7.45, -4.91], p=1.6029e-06, sign=0.0019531.
- Finite grammar extra rate 0.00%, baseline minus v7 mixed +0.00 pp [0.00, 0.00], p=1, sign=1.
- Explicit instruction M rate 9.02%, baseline minus v7 mixed +9.02 pp [5.52, 12.52], p=0.00025118, sign=0.0019531.
- Explicit instruction Y rate 29.03%, baseline minus v7 mixed -4.52 pp [-6.52, -2.52], p=0.00063592, sign=0.0019531.
- Explicit instruction extra rate 0.00%, baseline minus v7 mixed +0.00 pp [0.00, 0.00], p=1, sign=1.

The joint deletion transfer criterion is not supported.

Only 272 screens permit partial deletion. The grammar restricts coordinates to hundredths and strings to observed training values. It imposes a closed vocabulary. Comparisons to earlier runs also change batching.

# Coverage factorial on Q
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

## SmolVLM2 development gate

| Seed | History | Key | Valid | Agreement | Click hits | Pass |
|---|---|---|---|---|---|---|
| 413 | D | a | 200/200 | 27/200 | 17/145 | False |
| 413 | D | k | 200/200 | 27/200 | 16/145 | False |
| 413 | H | a | 400/400 | 88/400 | 33/290 | False |
| 413 | H | k | 399/400 | 87/400 | 29/290 | False |
| 414 | D | a | 200/200 | 25/200 | 14/145 | False |
| 414 | D | k | 200/200 | 25/200 | 16/145 | False |
| 414 | H | a | 400/400 | 88/400 | 37/290 | False |
| 414 | H | k | 400/400 | 86/400 | 36/290 | False |

Stopped after the one permitted calibration. No non-Qwen R replication was run. This development failure does not test the coverage predictions.

## Resource charges

| Stage | Generations | Training exposures | GPU hours |
|---|---|---|---|
| B | 63560 | 0 | 5.5909 |
| C | 186470 | 180000 | 31.3089 |
| D | 2400 | 6600 | 0.2767 |

See restoration8.json for the separate terminal audit.
