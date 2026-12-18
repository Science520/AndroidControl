# Cost and precision before main training

The earlier three history fits took 5,407 to 7,322 seconds including periodic validation. The archived 0.722 GPU hours covered 42,440 inference paths and zero training. Current speed lease used 32 images including maximal grids and longest inputs in 20.15 training seconds including reload and 48 long generation requests in 19.60 seconds. Allocator peaks 9.13 and 14.18 GB, total device peak 14,860 MiB. Cold start 17 s. First 600 pilot exposures took 225 s. Planning uses 0.45 s/train image, 0.41 s/request (long pilot), plus 120 s/card per lease. Upper column adds 25%. Storage is incremental and conservatively rounded. Actual accounting uses the whole lease span through verification times card count.

|Phase|exposures|requests|wall h|GPU h|upper GPU h|upper wall h|GiB|
|---|---:|---:|---:|---:|---:|---:|---:|
|Preparation + speed|32|48|0.25|0.023|0.029|0.32|44|
|Disposable|3200|1200|0.57|0.57|0.72|0.72|1|
|Calibration if needed|7998|1200|1.17|1.17|1.47|1.47|2|
|Nine fits plus gates|71982|10800|3.51|10.53|13.17|4.39|16|
|N|0|50580|2.02|6.06|7.58|2.53|1|
|Unseen English N|0|50580|2.02|6.06|7.58|2.53|1|
|Repeated E|0|44100|1.78|5.34|6.68|2.23|1|
|Balanced controls|0|8652|0.37|1.09|1.37|0.47|1|
|Analysis, paper and restoration reserve|0|0|6|0|0|7.5|2|

The nominal complete design is within 72 hours, 96 aggregate GPU hours, 128k exposures and 350k requests even under contingency. Per-job ceilings reserve larger amounts, reconciled after each lease. No new 9B fit planned. Its inference-only footprint was about 21 GiB, the three interfaces failed and no matching supervised memory and contract validation exists. Spending an adaptation run without a matched three-regime comparison would test a different question.

Meaningful theta magnitude 5 pp, target ordinary full width at most 6 pp. Based on C paired omission interactions with policy dependence preserved, simulate independent centered proxies for two regimes and contracts (precision.csv, 20,000 draws). At 562 tasks the proxy SD is 29.44 pp and width 4.86. Estimated conditional power at 1, 2, 3 and 5 pp is .13, .36, .68 and .98. With 10% missing and design effect two the width rises to 7.28. Assuming a further four-point between-fit SD, three-seed scenario power at five points falls to .40. The proxy cannot anticipate correlations in unseen comparisons. Missing rows block analysis, they do not shrink the planned denominator. No optional stopping.
