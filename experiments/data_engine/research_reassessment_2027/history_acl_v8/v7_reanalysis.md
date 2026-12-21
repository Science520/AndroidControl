# Reanalysis of v7
All additional comparisons are exploratory. T rates condition on an argument-taking declared type. X includes all declared types. Unknown declarations are kept separate. Conditioning on a reply does not identify a causal effect.

| Arm | Form | Declared type | Replies | Omitted | Status | Surplus |
|---|---|---|---:|---:|---:|---:|
| complete | T | absent | 3049 | 15 | 0 | 0 |
| complete | T | shown | 11986 | 2197 | 0 | 0 |
| complete | T | unknown | 69 | 0 | 0 | 0 |
| complete | X | absent | 3359 | 0 | 130 | 557 |
| complete | X | shown | 7663 | 0 | 1218 | 1223 |
| complete | X | unknown | 58 | 0 | 3 | 0 |
| mixed | T | absent | 3404 | 0 | 0 | 0 |
| mixed | T | shown | 11561 | 0 | 0 | 0 |
| mixed | T | unknown | 57 | 0 | 0 | 0 |
| mixed | X | absent | 3390 | 0 | 61 | 533 |
| mixed | X | shown | 7631 | 0 | 1070 | 1073 |
| mixed | X | unknown | 59 | 0 | 4 | 0 |
| type | T | absent | 3490 | 0 | 0 | 0 |
| type | T | shown | 11595 | 0 | 0 | 0 |
| type | T | unknown | 48 | 0 | 0 | 0 |
| type | X | absent | 3721 | 0 | 68 | 1090 |
| type | X | shown | 7305 | 0 | 1569 | 1584 |
| type | X | unknown | 54 | 0 | 10 | 0 |

Under H the complete arm emitted surplus fields in 1/1,751 argument-free declarations. X status counts out of 1,108 per seed (5106–5115) were 70, 161, 63, 455, 77, 80, 50, 119, 75, 201.

Under H the type arm emitted surplus fields in 18/2,038 argument-free declarations. X status counts out of 1,108 per seed (5106–5115) were 166, 71, 52, 485, 71, 129, 52, 101, 99, 421.

Under H the mixed arm emitted surplus fields in 0/1,602 argument-free declarations. X status counts out of 1,108 per seed (5106–5115) were 74, 71, 61, 438, 58, 57, 36, 86, 57, 197.

## Precision and margin sensitivity

H agreement for type minus complete was -2.70 pp [-3.25, -2.14].
H agreement for mixed minus complete was -0.26 pp [-0.84, 0.32].

Template bootstrap [-1.270, 0.757] pp using 20,000 crossed draws and reviewer RNG 20261221. The earlier v7 run used a different simulation seed and draw order.

| Margin (pp) | Seed interval | Template interval |
|---:|---|---|
| -0.5 | fail | fail |
| -1 | pass | fail |
| -1.5 | pass | pass |
| -2 | pass | pass |
| -3 | pass | pass |

One-sided 95% binomial upper reference bounds with zero events use 1 − 0.05^(1/n). Shared screens, seeds and cells violate independence, so these are illustrations under hypothetical independent units.
- 5,540 joint replies give 0.054%.
- 2,770 screen-seed pairs give 0.108%.
- 16,620 T replies give 0.018%.
- 10 seeds give 25.887%.

## Paired transitions

Of 2,212 control omissions, mixed training gave 628 agreements, 1,582 valid disagreements and two invalid replies. 2,014 retained the declaration and 77 became argument-free. With H, the original control agreed on 674 of those 2,212.

For 1,549 repaired clicks with click references, 38.5% met the 0.14 tolerance. Shuffling predictions within each seed and cell 20 times gave 11.4%. The H control achieved 41.9% on the 1,491 cases where it also emitted a valid click. Restricting mixed to those same cases gives 39.1%.
