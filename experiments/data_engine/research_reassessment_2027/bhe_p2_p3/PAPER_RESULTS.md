# Results for the partial offline release

The snapshot contains 216,356 of 239,784 new replies, with 23,428 missing, plus 35,296 P1 observations. The three non-Qwen models each completed 63,480 replies. Qwen contributes 25,916 fresh replies. Paired analyses use only parents with both arms and the entire model, panel and block grid. This leaves 3/8 Qwen parents for P3 A, 2/8 for P2 B and 2/8 for P3 B. The 400-screen Qwen P2 reference has all eight parents. The 8,780 replies outside complete blocks are in the observed-count tables. The interrupted-run rule uses coverage alone. No hold-out benchmark claim follows.

## P2 · different effects by architecture

On A, BHE attenuated the surplus gap for GLM by 20.25 points (Holm 0.0131) and the omission gap for UI-TARS by 1.54 points (Holm 0.0024). GLM's omission gap was already small. Gemma did not clear either corrected threshold. UI-TARS shares Qwen ancestry. The evidence supports the placement effect on one independent architecture, without a general two-effect replication. GLM and Gemma failed the earlier agreement gate.

For GLM A, Sham produced 503 surplus replies in 2,400 IN trials and six in 2,400 OUT trials. BHE produced 11 and zero. Agreement rose from 1,165 to 1,469 on IN, while OUT moved from 1,464 to 1,462. On IN, Sham's filtered score was 1,485. Moving the metadata outside or filtering can recover much of the strict gap. This is no evidence of a universal advantage over a grammar. See [the earlier grammar study](../bhe_grammar_q400/results/20261230T100742Z-a21e/REPORT.md) for the distinct decoder intervention.

|Panel|Model|Arm|Parents|TJ M %|TP M %|IN E %|OUT E %|L pp|K pp|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
|A|Qwen|S|8|4.46|0.37|26.31|0.00|4.08|26.31|
|A|Qwen|Z|8|0.12|0.00|0.06|0.00|0.12|0.06|
|A|GLM|S|6|0.17|0.00|20.96|0.25|0.17|20.71|
|A|GLM|Z|6|0.00|0.00|0.46|0.00|0.00|0.46|
|A|Gemma|S|6|2.31|0.17|0.42|0.00|2.15|0.42|
|A|Gemma|Z|6|0.06|0.00|0.00|0.00|0.06|0.00|
|A|UI-TARS|S|6|1.76|0.06|4.71|0.00|1.71|4.71|
|A|UI-TARS|Z|6|0.17|0.00|0.17|0.00|0.17|0.17|
|B|Qwen|S|2|0.00|0.00|7.02|0.00|0.00|7.02|
|B|Qwen|Z|2|0.00|0.00|0.00|0.00|0.00|0.00|
|B|GLM|S|6|0.29|0.00|15.79|0.88|0.29|14.91|
|B|GLM|Z|6|0.00|0.00|0.29|0.00|0.00|0.29|
|B|Gemma|S|6|10.82|0.00|0.29|0.00|10.82|0.29|
|B|Gemma|Z|6|0.00|0.00|0.00|0.00|0.00|0.00|
|B|UI-TARS|S|6|4.09|0.00|0.58|0.00|4.09|0.58|
|B|UI-TARS|Z|6|0.00|0.00|0.00|0.00|0.00|0.00|

The B comparison retains 57 episodes of 4,102 after exposure and image exclusion. All contain taps. The Qwen external family is incomplete. Other B models show heterogeneous sensitivity, including a much larger Sham omission gap for Gemma than GLM. The external result remains exploratory. Synthetic status is a serialization probe. No observed feedback or online outcome was tested.

## P3 · history argument names first

|Panel|Model|Arm|Parents|OO %|NO %|ON %|NN %|d O|d N|C|Empty penalty|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|A|Qwen|S|3|60.83|37.58|24.42|60.08|23.25|35.67|29.46|0.42|
|A|Qwen|Z|3|60.25|38.58|23.67|60.67|21.67|37.00|29.33|0.25|
|A|GLM|S|6|60.75|50.79|48.75|60.79|9.96|12.04|11.00|0.50|
|A|GLM|Z|6|61.21|46.12|40.38|60.88|15.08|20.50|17.79|-0.04|
|A|Gemma|S|6|57.12|48.29|22.88|56.58|8.83|33.71|21.27|0.04|
|A|Gemma|Z|6|56.71|41.42|22.50|56.50|15.29|34.00|24.65|0.38|
|A|UI-TARS|S|6|67.25|58.75|28.79|67.33|8.50|38.54|23.52|1.08|
|A|UI-TARS|Z|6|66.92|52.83|30.17|66.21|14.08|36.04|25.06|0.62|
|B|Qwen|S|2|37.72|29.82|7.89|38.60|7.89|30.70|19.30|-0.88|
|B|Qwen|Z|2|38.60|31.58|7.89|38.60|7.02|30.70|18.86|1.75|
|B|GLM|S|6|38.89|36.55|35.09|38.60|2.34|3.51|2.92|0.88|
|B|GLM|Z|6|36.55|27.78|27.19|38.60|8.77|11.40|10.09|0.00|
|B|Gemma|S|6|28.95|24.56|6.73|30.41|4.39|23.68|14.04|-0.58|
|B|Gemma|Z|6|28.95|17.54|7.02|30.12|11.40|23.10|17.25|0.29|
|B|UI-TARS|S|6|35.96|35.38|6.73|35.38|0.58|28.65|14.62|1.17|
|B|UI-TARS|Z|6|35.67|33.63|7.02|35.67|2.05|28.65|15.35|0.58|

For Qwen Sham, the two simple effects were 23.25 and 35.67 points on A, and 7.89 and 30.70 on B. The moderation C(S) minus C(Z) was 0.12 and 0.44 points respectively. These are incomplete comparisons. For each of the other models moderation was negative on both panels. In particular, GLM A moved from C=11.00 to 17.79. BHE can increase sensitivity to a spelling mismatch. Both naming directions should be reported. One alternative vocabulary cannot establish a general mechanism.

Under mismatch, Qwen Sham A had 31.00% strict agreement and 60.54% with unambiguous aliases allowed. Operation agreement was 84.54%. The alias score is diagnostic. The model can emit the right operation and use an illegal field. An interface that insists on exact spelling would still reject it.

## Prespecified families and uncertainty

Effects are in percentage points. Seed intervals use paired parents. Crossed intervals independently resample parents and whole episodes, retaining tap strata. The unadjusted p-values of incomplete comparisons are descriptive only. Their family slots remain one. Constant tests have undefined t statistics. Absence of significance is inconclusive.

|Panel|Model|Test|Pairs|Cases|Estimate|Seed 95%|Crossed 95%|Holm p|
|---|---|---|---:|---:|---:|---|---|---:|
|A|Qwen|C_S|3|400|29.46|[16.06, 42.86]|[23.33, 35.42]|n/a|
|A|Qwen|B|3|400|0.12|[-4.47, 4.72]|[-2.21, 2.33]|n/a|
|A|GLM|L_gap|6|303|0.17|[-0.02, 0.35]|[0.00, 0.55]|0.1880|
|A|GLM|K_gap|6|400|20.25|[10.87, 29.63]|[13.50, 27.79]|0.0131|
|A|Gemma|L_gap|6|303|2.09|[-0.16, 4.34]|[0.50, 4.13]|0.1880|
|A|Gemma|K_gap|6|400|0.42|[-0.22, 1.05]|[0.00, 1.17]|0.1880|
|A|UI-TARS|L_gap|6|303|1.54|[1.07, 2.01]|[0.66, 2.64]|0.0024|
|A|UI-TARS|K_gap|6|400|4.54|[1.37, 7.71]|[2.12, 7.46]|0.0568|
|B|Qwen|L_S|2|57|0.00|[0.00, 0.00]|[0.00, 0.00]|n/a|
|B|Qwen|L_gap|2|57|0.00|[0.00, 0.00]|[0.00, 0.00]|n/a|
|B|Qwen|K_S|2|57|7.02|[-59.86, 73.89]|[0.00, 17.54]|n/a|
|B|Qwen|K_gap|2|57|7.02|[-59.86, 73.89]|[0.00, 17.54]|n/a|
|B|Qwen|C_S|2|57|19.30|[8.15, 30.44]|[11.84, 27.19]|n/a|
|B|Qwen|B|2|57|0.44|[-5.13, 6.01]|[-2.63, 3.51]|n/a|

## Reviewer-facing limits

An action record can omit information that the next executable command requires. Reordering log syntax or attaching metadata differently changes both the representation and token count. On Qwen A, mean lengths were 637.31 and 632.66 tokens for TJ and TP, and 664.48 and 668.55 for IN and OUT. The comparisons do not measure real interface frequencies. The zero-invalidity result for prior reconstructed named taps used 41 selected cases and a different schedule. It does not guarantee legality under new key vocabularies. Eligibility and overlapping apps restrict generalization. No result establishes planning improvement, causal imitation, online task success or a cost advantage.
