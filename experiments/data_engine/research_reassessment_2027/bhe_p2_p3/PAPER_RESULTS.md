# P2 and P3 offline results

All 239,784 planned new replies were sealed and scored, including the 23,428 generated after switching to shared GPU scheduling. Each non-Qwen backbone contributed 63,480 replies. Qwen contributed 49,344. All 26 pairs are complete on each panel. P2 on A reuses 35,296 P1 responses from eight Qwen pairs. The 656 P1 naming observations were checked and excluded. P3 uses new anchors throughout. A is previously studied and B is a small transfer panel. The archived comparisons contribute no fresh replications.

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
|B|Qwen|S|8|1.10|0.00|11.62|0.22|1.10|11.40|
|B|Qwen|Z|8|0.00|0.00|0.00|0.00|0.00|0.00|
|B|GLM|S|6|0.29|0.00|15.79|0.88|0.29|14.91|
|B|GLM|Z|6|0.00|0.00|0.29|0.00|0.00|0.29|
|B|Gemma|S|6|10.82|0.00|0.29|0.00|10.82|0.29|
|B|Gemma|Z|6|0.00|0.00|0.00|0.00|0.00|0.00|
|B|UI-TARS|S|6|4.09|0.00|0.58|0.00|4.09|0.58|
|B|UI-TARS|Z|6|0.00|0.00|0.00|0.00|0.00|0.00|

The B comparison retains 57 episodes of 4,102 after exposure and image exclusion. All contain taps. The Qwen external family has all eight paired parents. Other B models show heterogeneous sensitivity, including a much larger Sham omission gap for Gemma than GLM. The external result remains exploratory. Synthetic status is a serialization probe. No observed feedback or online outcome was tested.

### What transfers on Qwen?

Over 456 B trials per cell, Sham emitted 53 surplus replies on IN and one on OUT. Only 33 of the 53 contained the literal status key. BHE had zero surplus replies on either template. The surplus gap fell by 11.40 points with all eight parents positive (Holm 0.0115). In contrast, the omission totals were five versus zero for Sham and zero versus zero for BHE. Only 2 parents showed a positive omission change (Holm 0.4991). P1 on A had a larger Sham omission gap. Panel separation, source overlap and the small denominator limit generalization.

The reduction in syntax errors did not imply an equal gain in action agreement. On B IN the strict match count moved from 160 to 162 and operation agreement from 335 to 333. Filtering Sham IN yielded 170 filtered matches. Moving status outside yielded 170 strict matches with Sham. BHE OUT gave 167. BHE IN minus Sham OUT was -1.75 points in strict agreement. This comparison changes both training and formatting. The two representations differ in token length as well as structural attachment.

## P3 · history argument names first

|Panel|Model|Arm|Parents|OO %|NO %|ON %|NN %|d O|d N|C|Empty penalty|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|A|Qwen|S|8|60.72|45.44|24.28|60.31|15.28|36.03|25.66|0.34|
|A|Qwen|Z|8|60.19|46.53|24.00|59.78|13.66|35.78|24.72|0.22|
|A|GLM|S|6|60.75|50.79|48.75|60.79|9.96|12.04|11.00|0.50|
|A|GLM|Z|6|61.21|46.12|40.38|60.88|15.08|20.50|17.79|-0.04|
|A|Gemma|S|6|57.12|48.29|22.88|56.58|8.83|33.71|21.27|0.04|
|A|Gemma|Z|6|56.71|41.42|22.50|56.50|15.29|34.00|24.65|0.38|
|A|UI-TARS|S|6|67.25|58.75|28.79|67.33|8.50|38.54|23.52|1.08|
|A|UI-TARS|Z|6|66.92|52.83|30.17|66.21|14.08|36.04|25.06|0.62|
|B|Qwen|S|8|37.72|34.87|7.89|37.28|2.85|29.39|16.12|-0.88|
|B|Qwen|Z|8|36.40|35.53|7.89|37.06|0.88|29.17|15.02|-0.22|
|B|GLM|S|6|38.89|36.55|35.09|38.60|2.34|3.51|2.92|0.88|
|B|GLM|Z|6|36.55|27.78|27.19|38.60|8.77|11.40|10.09|0.00|
|B|Gemma|S|6|28.95|24.56|6.73|30.41|4.39|23.68|14.04|-0.58|
|B|Gemma|Z|6|28.95|17.54|7.02|30.12|11.40|23.10|17.25|0.29|
|B|UI-TARS|S|6|35.96|35.38|6.73|35.38|0.58|28.65|14.62|1.17|
|B|UI-TARS|Z|6|35.67|33.63|7.02|35.67|2.05|28.65|15.35|0.58|

For Qwen Sham, the two simple effects were 15.28 and 36.03 points on A, and 2.85 and 29.39 on B. The moderation C(S) minus C(Z) was 0.94 and 1.10 points respectively. Both panels use all eight Qwen pairs. For each of the other models moderation was negative on both panels. In particular, GLM A moved from C=11.00 to 17.79. BHE can increase sensitivity to a spelling mismatch. Both naming directions should be reported. One alternative vocabulary cannot establish a general mechanism.

Under mismatch, Qwen Sham A had 34.86% strict agreement and 60.64% with unambiguous aliases allowed. Operation agreement was 84.42%. The alias score is diagnostic. The model can emit the right operation and use an illegal field. An interface that insists on exact spelling would still reject it.

On B the corresponding strict and alias-normalized rates were 21.38% and 37.39%. The original-output direction was much smaller than the renamed-output direction, especially on B. The no-log Sham penalties were 0.34 and -0.88 points on A and B. For Qwen the alignment contrast passed correction on A and B (Holm 2.976e-06 and 2.71e-06). Moderation did not pass on either (Holm 0.0983 and 0.0983). Both crossed moderation intervals span zero. This supports a vocabulary-specific alignment effect, with limited evidence for a benefit from BHE against spelling mismatch.

### Where the mismatch appears

For the original-history, renamed-output cell on B, Sham produced 294 invalid replies among 456. The requested operation was still correct in 329 of 456 replies overall. All 294 history-only spelling errors in this cell counted as strict failures. With the opposite mismatch there were 39 invalid replies. The BHE interaction was small, and the BHE matched-cell means also fell slightly on B. This prevents a straightforward robustness interpretation.

## Prespecified families and uncertainty

Effects are in percentage points. Seed intervals use paired parents. Crossed intervals independently resample parents and whole episodes, retaining tap strata. All 14 slots are represented. Descriptive comparisons outside these families do not support additional significance claims. Constant tests have undefined t statistics. Absence of significance is inconclusive.

|Panel|Model|Test|Pairs|Cases|Estimate|Seed 95%|Crossed 95%|Holm p|
|---|---|---|---:|---:|---:|---|---|---:|
|A|Qwen|C_S|8|400|25.66|[21.81, 29.50]|[21.52, 30.28]|2.98e-06|
|A|Qwen|B|8|400|0.94|[-0.10, 1.98]|[-0.34, 2.08]|0.0983|
|A|GLM|L_gap|6|303|0.17|[-0.02, 0.35]|[0.00, 0.55]|0.1880|
|A|GLM|K_gap|6|400|20.25|[10.87, 29.63]|[13.50, 27.79]|0.0131|
|A|Gemma|L_gap|6|303|2.09|[-0.16, 4.34]|[0.50, 4.13]|0.1880|
|A|Gemma|K_gap|6|400|0.42|[-0.22, 1.05]|[0.00, 1.17]|0.1880|
|A|UI-TARS|L_gap|6|303|1.54|[1.07, 2.01]|[0.66, 2.64]|0.0024|
|A|UI-TARS|K_gap|6|400|4.54|[1.37, 7.71]|[2.12, 7.46]|0.0568|
|B|Qwen|L_S|8|57|1.10|[-0.97, 3.16]|[0.00, 3.95]|0.4991|
|B|Qwen|L_gap|8|57|1.10|[-0.97, 3.16]|[0.00, 3.95]|0.4991|
|B|Qwen|K_S|8|57|11.40|[5.38, 17.43]|[4.82, 18.86]|0.0115|
|B|Qwen|K_gap|8|57|11.40|[5.38, 17.43]|[4.82, 18.86]|0.0115|
|B|Qwen|C_S|8|57|16.12|[13.83, 18.40]|[10.09, 22.70]|2.71e-06|
|B|Qwen|B|8|57|1.10|[0.01, 2.19]|[-0.55, 2.96]|0.0983|

## Runtime and provenance

The first inspection covered 216,356 replies. The continuation kept the original inputs, parameters, training parents and physical device pairing. It completed the fixed grid with shared devices. All original scores were preserved. An interrupted worker resumed after its holder check, with 190 missing replies and no repeated completed trials. The offline total was 50.98 device-hours, including shared time and technical checks. See [runtime evidence](AUDIT.md) for timing boundaries.

## Reviewer-facing limits

An action record can omit information that the next executable command requires. Reordering log syntax or attaching metadata differently changes both the representation and token count. On Qwen A, mean lengths were 637.31 and 632.66 tokens for TJ and TP, and 664.48 and 668.55 for IN and OUT. The comparisons do not measure real interface frequencies. The zero-invalidity result for prior reconstructed named taps used 41 selected cases and a different schedule. It does not guarantee legality under new key vocabularies. Eligibility and overlapping apps restrict generalization. No result establishes planning improvement, causal imitation, online task success or a cost advantage.
