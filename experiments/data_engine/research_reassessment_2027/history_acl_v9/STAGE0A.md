# Stage 0A reconciliation, 22 December 2026

**The two reported filter comparisons differ in their estimand.** This is a post hoc baseline correction. The original v8 outcomes and decisions stand. The source is the v8 review, finding F2, and its companion a2_interpret.py. The last comprehension in that script uses stripped outputs on both sides. The table shows raw Both in the adjacent column. Those operations differ for Q8 and Q9.

The CPU check used saved output text, termination tokens, gold records and tokenized training schedules. It did not read any sealed test records or use reviewer pickle files. It compared strict scores against archived scores on 33,240 R replies and 99,750 Q replies. All matched. Differences below are paired over ten seeds in percentage points with two-sided 95% Student intervals. No multiplicity adjustment was applied to these exploratory contrasts.

## Key filter

Keep the requested action-type key and the fields for its declared operation, dropping additional keys. Do not insert missing keys, change values or use a reference to select fields. Each rate includes 2,850 replies. Changes of a single reply matter at the reported precision.

| Cell | Raw Full | Filtered Full | Raw Both | Filtered Both | Raw Both minus filtered Full | Filtered Both minus filtered Full |
|---|---:|---:|---:|---:|---:|---:|
| Q6 sampled | 46.42% | 62.70% | 63.75% | 63.75% | +1.05 [−0.12, 2.22] | +1.05 [−0.12, 2.22] |
| Q7 status | 40.53% | 62.70% | 63.61% | 63.61% | +0.91 [0.01, 1.81] | +0.91 [0.01, 1.81] |
| Q8 new name | 48.67% | 62.84% | 63.65% | 63.68% | +0.81 [−0.24, 1.86] | +0.84 [−0.24, 1.92] |
| Q9 plausible | 53.26% | 62.81% | 62.46% | 62.81% | −0.35 [−1.50, 0.80] | 0.00 [−1.22, 1.22] |

The first comparison assesses the unfiltered learned policy against a cheap alternative. The second asks whether training still matters with the same filter downstream of either policy. The original numerical estimates reproduce for the second comparison. The first changes by one agreement on Q8 and ten on Q9. The intervals do not establish equivalence. The filter cannot supply missing coordinates.

## Grammar

All 37 typing references on R were absent from the training vocabulary after case folding and trimming. The closed grammar agreed on 0 of 1,480 typing trials. The non-typing subset removes those 37 screens. It does not guarantee reachability of every other reference.

| Comparison | All 277 screens | 240 non-typing screens |
|---|---:|---:|
| Grammar minus Mix | −6.18 [−7.45, −4.91] | −0.21 [−1.59, 1.18] |
| Grammar minus unrestricted Full | −2.21 [−3.66, −0.76] | +4.30 [2.58, 6.02] |

The original all-screen difference is confounded by the closed vocabulary. Removing typing changes the evaluation population. Neither comparison isolates an effect of structural constraints on action choice.

## Training and uncertainty

All 240,000 paired continuation exposures matched their Full target tokens and item order across the four alternative arms. Means per seed follow. Deletion changed 2,327.7 inputs with 1,540.2 diagnostic deletions. Insertion changed 2,416.8 with 1,595.2 diagnostic insertions. Both changed 2,381.0, with 502.3 deletion witnesses, 512.0 insertion witnesses and 550.9 records at the example level with mixed deletion and non-deletion for the same target type. This last statistic follows the reviewer's counting rule. It does not exhaust conflicts over which appended name is displayed.

Sham changed spacing on 2,416.8 rows, key order on 2,067.8 and the first position of the type key on 1,932.2. No parsed record changed. Sham divided by Full gave 0.480 [0.340, 0.636] for omission and 0.594 [0.540, 0.645] for familiar surplus, using 20,000 paired seed resamples with NumPy seed zero. These values do not identify which part of Sham matters.

## Reproduction

Run `bash cpu9.sh corrections9.py` in the authorized workspace. The two independent steps also accept `replies` and `training` as separate arguments. Outputs are corrections9.csv, ratios9.csv and exposures9.csv. The stored materials used by these checks stay private. No model inference, training or model download occurred.

## Resolution

Use raw Both versus filtered Full to compare a standalone model with a postprocessor. Report the matched postprocessing comparison beside it as a sensitivity analysis. No rounding tolerance was relaxed. The command python verify0a.py now reconstructs the two intervals for each cell from filter_counts9.csv, which contains counts for each of the ten seeds. Neither comparison is confirmatory.
