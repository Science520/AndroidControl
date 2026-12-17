# How a JSON Key Shifts the Estimated Value of GUI Action History

Anonymous ACL submission

## Abstract

An abbreviated action log can describe the past while resembling an incomplete answer. We test whether the measured benefit of history depends on the key used to label past actions, holding the requested JSON response fixed. Across three fitted policies on 490 held-out AndroidControl interruptions, type-only logs changed strict next-action agreement by $-7.55$ percentage points with `action` and $+2.11$ with `kind`, relative to omission. The prespecified joint sign test failed. The direct difference was 9.66 points (95% paired interval 7.41 to 11.97) and remained positive on 300 GUIOdyssey interruptions. A fixed-vocabulary crossover links key assignment to conditional stopping preferences, with detectable position effects. We recommend checking alternative log renderings and counting valid errors alongside correct actions.

## A history ablation has two roles

A user asks an agent to find a train. The last action was a click. A compact log can represent that fact as `{"action":"click"}`. This is an informative record of the past and an invalid answer for the future. A new click needs coordinates. If the model follows the shape of the log, deleting history removes both evidence about progress and an example of how to end a response.

A common way to measure the value of history is to compare an agent with and without a log. We ask whether the *sign* of this comparison depends on the name of one field. We hold the screenshot, natural-language goal, action values and required answer format fixed within each renaming. Our outcome is offline agreement with a demonstration.

#### What is already known.

ScaleTrack compares training and testing with instructions or actions (Huang et al. 2025, Table 5). Harness Tax finds that replacing full histories with operation briefs hurts mean scores under a single screenshot (Zhao et al. 2026, sec. 5). GUICourse uses different action formats across models (Chen et al. 2025). Tool names and equivalent interfaces affect performance (Lee et al. 2026; Liu et al. 2026), and equivalent prompts can yield different evaluations (Sclar et al. 2024). Our comparison keeps the requested response identical, varies a key *inside past records*, and tests the resulting ablation against the same omitted-log baseline.

## Paired evaluation

#### Conditions.

We use a current image and goal alone ($D$), add one to three chronological records including arguments ($H$), or project each record to its type ($T$). In each log we label the type `action`, `event` or `kind`. Subscripts e and k denote the aliases. Renamings change exactly one token per record. Every answer must still use `action`. No parser repairs are allowed.

#### Data and policies.

We reconstruct a pool from the training partition of AndroidControl (Li et al. 2024). We remove prior training and evaluation episodes and screen overlaps before assigning samples. In a previously examined block C of 1,000 interruptions, the strict gain from abbreviated history over $D$ was $-6.73$, $-3.07$ and $+4.07$ percentage points (pp) for `action`, `event` and `kind`. The last comparison was a discovery. We locked the test on the remaining 490 episodes (E), one interruption each, before generating their responses. All conditions use the same three fixed Qwen2.5-VL-3B-Instruct policies (<span class="nocase">Bai et al.</span> 2025) fitted with low-rank adapters (Hu et al. 2021) on goals, images and recent histories.

#### Outcome.

A unique-key JSON object can declare the correct type ($A$) yet omit a required argument. Let $V$ indicate a valid action of the correct type and $Y$ strict agreement. Pointers require normalized Euclidean distance at most 0.14. Back, home and wait require no arguments. We retain malformed answers as errors. In line with work separating compliance and performance (Long et al. 2025; Yuan et al. 2026), we report the identity
``` math
Y=A-(A-V)-(V-Y).
```
It distinguishes loss at validation from incorrect arguments after validation. It gives no causal mediation estimate.

#### Decision rule.

For $n$ episodes and $m$ fitted policies, the gain in pp is
``` math
g(b)=\frac{100}{n}\sum_i\frac{1}{m}\sum_s
 [Y_{is}(b)-Y_{is}(D)] .
```
We resample whole episodes 20,000 times, keeping all policies and arms together. For a joint reversal on E we require the upper limit for $g(T)$ below zero and the lower limit for $g(T_{\mathrm{k}})$ above zero in separate two-sided 97.5% percentile intervals (Bonferroni). A difference between log formats alone cannot establish a reversal. Other intervals are pointwise 95%.

#### Separate comparisons.

We transfer the fixed policies to 300 filtered GUIOdyssey interruptions (O) (Lu et al. 2024). We also run two goal-only adapters (G) on E to probe sensitivity to training exposure. Their native input is $D$. Selection uses training records and development competence. Neither comparison selects the primary test.

## What replicated?

![Gain over omitting history with pointwise 95% intervals. Thin extensions mark 97.5% intervals for the two primary E contrasts. G reuses the E episodes.](benefits.png)

*Gain over omitting history with pointwise 95% intervals. Thin extensions mark 97.5% intervals for the two primary E contrasts. G reuses the E episodes.*

#### A large gap with an uncertain sign.

On E, strict agreement was 55.37% for $D$, 47.82% for $T$ and 57.48% for $T_{\mathrm{k}}$. All three fitted policies moved from a negative to a positive point estimate. In C this held for only two, as the third already started at $+0.40$ pp. The adjusted interval for $g(T)$ was $-7.55$ \[$-11.09$, $-3.95$\] pp. For $g(T_{\mathrm{k}})$ it was $+2.11$ \[$-0.75$, $4.90$\]. Thus our primary joint sign test failed. The corresponding ordinary 95% intervals were \[$-10.68$, $-4.42$\] and \[$-0.34$, $4.56$\]. The direct gain from renaming was $+9.66$ \[7.41, 11.97\] pp, with individual estimates of $+10.20$, $+15.10$ and $+3.67$ (Figure 1).

#### Does the result extend to full logs?

Full records with the original key gained 10.07 \[6.87, 13.33\] pp over omission. Renaming those records to `kind` reduced agreement by 1.36 \[0.20, 2.52\] pp. The direction of this exploratory comparison cautions against a general rewrite rule. For the alternative `event`, abbreviated logs still trailed omission by 5.03 pp. With $I$ denoting invalidity, the earlier prespecified C interaction
``` math
[I(T)-I(T_{\mathrm{e}})]-[I(H)-I(H_{\mathrm{e}})]
```
was $+6.97$ pp. The E estimate was $+6.80$ \[5.10, 8.64\]. Every full-log arm had zero invalid responses on both cohorts. This floor makes the interaction numerically equal to the abbreviated change.

![Destinations of initially invalid T outputs under Tk. Numbers are counts among the invalid proposals in each row. Primary scores include all proposals.](flows.png)

*Destinations of initially invalid T outputs under Tk. Numbers are counts among the invalid proposals in each row. Primary scores include all proposals.*

#### Where did the gains come from?

Among 1,470 E policy–episode pairs, 333 outputs under $T$ were invalid. All omitted required fields. Under $T_{\mathrm{k}}$, 155 of these became correct, 126 became valid errors and 52 remained invalid (Figure 2). Another 16 valid errors became correct, while 29 correct answers became errors. Across all pairs the net change was 142 correct answers and 136 additional valid errors. Declaration matches actually fell by three. The accounting identity gives $142=-3-(-238)-93$. For pairs with the same declared type on both sides there were 160 wins and nine losses. This net of 151 exceeds the overall gain because other pairs lost nine. In C the corresponding net was 309 (321 wins, 12 losses) out of 324. Only 19 additional outputs declared the correct type in C. The net increase in valid errors was 269. A gain in executable responses can therefore coexist with a substantial increase in executable errors.

#### Which histories?

When the next type repeated the last type, the gain on E was 15.60 \[12.00, 19.33\] pp over 250 episodes. If it appeared only earlier, the gain was 14.12 \[6.78, 22.60\] over 59. When absent, the net was 0.00 \[$-2.21$, 2.03\] over 181. The 48 cases requiring no arguments showed a loss of 9.03 \[2.08, 17.36\] pp. With arguments required, the gain was 11.69 \[9.35, 14.10\] pp over 442 episodes. Across one, two and three visible records the gains were 3.97, 10.17 and 16.67 pp. Length covaries with the opportunity to repeat types. These exploratory groups use the recorded next action, which is unavailable to an agent at decision time.

#### Transport.

On O, omission yielded 226 matches in 900 proposals. $T$ and $T_{\mathrm{k}}$ both exceeded omission on average, by 4.67 and 8.89 pp. The direct gain was 4.22 \[2.22, 6.33\] pp. Of 137 invalid proposals, 41 became correct and 88 became valid errors. For G, validity under the native goal-only prompt was 100%. Full history decreased agreement by 5.51 pp. Yet the direct abbreviated rename gained 3.57 \[1.84, 5.41\] pp, positive for both fits. Comparing the same two seeds on E, the history-trained policies gained 9.08 \[6.12, 12.04\] pp more from the rename. These fits exhibit sensitivity even without logs in this fine-tuning stage. Prior template exposure in the shared base is unknown.

An archived Qwen3.5-9B interface failed its development checks. Even the third variant produced only 39 valid outputs in 120 unknown-status requests. We therefore have no free-generation comparison across base models.

## Which type is followed by a stop?

Synonym substitution can reduce demonstration copying (Lyu et al. 2023). Lexical overlap affects structural priming at individual tokens (Jumelet et al. 2024), and sentence generation also depends on coherence (Pucci et al. 2026). A uniform change from `action` to `kind` cannot separate a global word preference from a type-specific continuation.

![Within each history format, X and Z swap two keys. Values and order stay fixed. The schematic omits braces in the log. We score both responses for each queried type, including one absent from the log.](intervention.png)

*Within each history format, X and Z swap two keys. Values and order stay fixed. The schematic omits braces in the log. We score both responses for each queried type, including one absent from the log.*

We select the latest argument-bearing type $p$ and the latest earlier distinct such type $q$ from the history alone. In X, $p$ carries `action` and $q$ carries `kind`. Z swaps these assignments (Figure 3). All other records are identical. X and Z have identical token multisets. We compute $L_t$ as log probability of the closing prefix minus that of continuing to an argument key after declaring $t$. We score the divergent token paths without EOS. Define
``` math
S=\tfrac12\{L_p(X)-L_p(Z)+L_q(Z)-L_q(X)\}.
```
A common shift for both queries cancels. Our single secondary contrast is $S_T-S_H$, predicted positive if the matching key favors closure particularly in abbreviated records. We also measure the signed X minus Z shift for an absent type. This probes position effects, though the absent query has no matched record. These are forced prefixes, never task predictions.

#### Results.

Only 127 of 490 E histories qualified. $S_T$ was 2.48 nats and $S_H$ was 0.22. Their difference was 2.26 \[1.95, 2.58\]. The newer and older signed components of $S_T$ were 1.37 and 3.59. Mean mass outside the two paths was 0.17%. A global key-count effect alone predicts no alignment in this design. The positive older component also challenges a rule that consults only the latest action.

#### A control with cancellation.

For an absent type $r$, the X minus Z shift was 0.14 \[$-0.02$, 0.29\] in $T$ and 0.11 \[0.03, 0.19\] in $H$. Their difference was 0.03 \[$-0.13$, 0.19\]. This near-zero average hides opposite shifts. Where each selected type occurred once, the difference was 0.27 \[0.06, 0.47\] over 70 histories. Where either recurred it was $-0.26$ \[$-0.49$, $-0.04$\] over 57. These exploratory splits leave room for ordering and lexical associations to interact. The crossover does not isolate a copying mechanism.

#### One space changes the diagnostic.

In two pilots on the same 68 C episodes, we compared compact history with one additional JSON space after each historical type value. The contrast $S_T-S_H$ fell from 1.95 to 0.03 nats. Average probability outside the two scored continuations rose from 0.22% to 44.00%. The paths were unchanged, but often covered little of the next-token distribution. We kept only the compact diagnostic for E. We cannot infer that spacing reduces omissions during generation.

## Implications for evaluation

#### Report what the comparison identifies.

On E, abbreviated records labeled `action` lose to an omitted log. Renaming them changes that estimate substantially, but the evidence for a gain over omission remains inconclusive. On O, even the original abbreviation has a positive mean gain. A field-preserving history ablation estimates the value of a specific representation under an output contract. Treating that estimate as the value of the action information alone obscures an avoidable source of evaluation variance.

#### A discriminating next test.

One possibility is that records serve as local examples of the required response. Another is that a familiar field has a learned association with a particular continuation. To distinguish them, one could balance two key names in training and independently randomize the required response key and historical key. Does elevated omission move with the match between the two keys, or stay with a particular word? The present study fixes the response key throughout.

## Conclusion

The direct effect of relabeling abbreviated history replicated across two datasets for the same policies. The primary sign test failed. We recommend reporting an omitted-log baseline, an information-preserving relabeling and the transitions from invalid outputs to both correct actions and valid errors. A separate evaluation is required for full logs, where the same change can hurt.

## Limitations

We study offline next-action agreement with a single demonstration. A different valid click may be useful. A matching click may still fail in an application. The radius affects the endpoint, and the chronological record is taken from a demonstration rather than generated during deployment. Displayed histories are short. We do not estimate performance on long histories, online trajectories, or a new population of users.

The cohorts come from screened training partitions. The filters reduce visible overlap while changing the mixture of tasks. They do not certify independence from pretraining, from repeated applications or from semantically similar goals. The fixed policies share a base and a training recipe. Bootstrap intervals condition on these policies. They do not describe variability from new training runs. The goal-only comparison also changes the match between training and evaluation inputs. No common-interface result is available for a second base model.

Equal token counts preserve length but leave lexical frequency, semantics, order and token associations free to matter. The crossover mixes keys within one log. Its two-type requirement excludes many repeated-action histories. Queries about an absent type may have very low probability in free generation. Our diagnostic compares two token paths rather than marginalizing over all ways of closing or continuing (Holtzman et al. 2021; Oh and Schuler 2024). It cannot establish a copying circuit or decompose the free-generation effect into causal mechanisms.

## Ethical considerations

Existing screenshots and text can contain personal information. We used restricted storage and synthetic illustrations. No application actions were executed. We report aggregates and do not distribute raw trajectories or models. We did not audit every source screen for sensitive content. Our use is noncommercial research. The AndroidControl datasheet describes Apache 2.0 and noncommercial use. GUIOdyssey is distributed under CC BY 4.0. The 3B base carries the Qwen Research License. Redistribution of derivative artifacts needs separate review.

A format change can produce more executable errors, including incorrect pointer actions. Systems that mediate consequential interactions need independent checks of intent and target. Increased parseability alone gives no evidence of user authorization or safety.

## Cohort construction and exclusions

Each unit is one episode with one interruption. Before selecting outcomes we reproduced the previous ordered list, including its image and episode exclusions. We used the original training partition for a controlled holdout. Neither dataset contributes an official test example. The sample is conditional on the following deterministic screening rule.

#### AndroidControl.

The source inventory contained 13,526 train and validation episodes. Remove 5,068 episodes in the union of adapter training, prior validation, probes, review candidates, pilot inputs and earlier screening sets. Sort the remaining 8,458 by the SHA-256 digest of `resume-v1|` followed by the episode identifier. Separately rank noninitial steps by the digest of `cut-v1|` and the source identifier. Use the lowest-ranked step without redrawing. Exclude 943 short or discontinuous episodes. The start and interruption must be visually distinct from each other, from screens associated with excluded episodes, and from previously retained pairs. Reject if the Hamming distance between 256-bit difference hashes is at most two. This removes 2,765 more episodes.

The resulting 4,750 pairs exactly match the earlier inventory. In zero-based half-open notation, development and an earlier resumption study used $[0,1060)$, earlier action ablations used A $[1060,2060)$, and field-name discovery used C $[3060,4060)$. The intervening block $[2060,3060)$ and validation block $[4060,4260)$ remain closed for prediction. In A, type-only histories produced 657 omissions of required arguments in 3,000 proposals. This motivated studying the field itself. We use E $[4260,4750)$ once. We checked the earlier run inventory, fitted-policy exposure records, and the prior episode identifiers. This supports freshness within the audited project. It cannot certify all external uses of the source dataset.

#### GUIOdyssey.

We intersected the training lists of the random, task, device and app splits and excluded the union of their test IDs. We checked all 4,102 eligible source annotations against their recorded Git blob hashes and independently recomputed targets, goals, order and history for 62,079 steps. We used the high-level goal and excluded generated low-level instructions. Pointers use the first point divided by 1,000. Scroll direction refers to content brought into view, opposite the dominant finger displacement. We retain typing, home and back as mapped. We never map a terminal marker to wait.

A prior split contained 485 development screens near matched training screens, involving 420 training episodes and 11 identical RGB pairs. We reproduced those counts. We removed all 2,461 matched training episodes, 200 development episodes and 200 probe episodes. We sorted the remaining episodes by the digest of `acl3-go-order|` and episode ID and chose the noninitial step of minimum digest using `acl3-go-cut|` and source ID. Of 1,241 candidates, 125 completed, 11 incomplete, one recent-app reference and seven unsupported histories were excluded. Of 1,097 comparable interruptions, three were exact RGB matches and 228 further screens met the near criterion in our ordered scan. We retained the first 300 passing cases. Another 566 passed against the fixed selected set beyond the cap. No overlap was found for the retained interruptions against matched training, cached evaluation, the 9,500 retained AndroidControl start and interruption screens or each other. The check compares displayed images, not every unseen state of each trajectory. It cannot detect all semantically equivalent states.

## Policy and scoring details

All adapters use the same 3B base revision, starting with `66285546d2b8`. The three history fits use seeds 20261125, 20261126 and 20261127. The two goal fits use the first two. Training used 4,000 examples, 8,000 image exposures per fit, 2,000 optimization steps, rank eight and learning rate $2\times 10^{-4}$. All checkpoints are final. No training or hyperparameter tuning occurred in this evaluation. For G we required at least 95% validity and 40% strict agreement on existing development results. The two fits had 99.86% and 100% validity, and 57.39% and 55.94% agreement on 690 examples. Screen-only and step-instruction fits lack the matched goal interface.

#### Input.

The user block begins with `Goal:` and the goal text. $D$ ends with `Choose the next action.` on the next line. History conditions insert `Previous actions:` followed by one numbered compact JSON object per line before this final instruction. We keep the last three records, or all available records when fewer. We preserve the two earlier out-of-range click values in C. The output contract is unchanged across all arms. It requests one JSON object and forbids explanations. Its type field must be `action`. The exact field sets appear in Table 1.

<div id="tab:schema">

| Type              | Added to `action`             |
|:------------------|:------------------------------|
| click, long_press | x and y, numbers in $[0,1]$ |
| scroll            | direction (one of four)       |
| type              | text string                   |
| open_app          | app_name string               |
| back, home, wait  | no other fields               |

A valid action has exactly the required fields. Duplicate keys and non-finite numbers are invalid.

</div>

#### Decoding and auditing.

We use Transformers 4.51.3, PyTorch 2.6.0, bfloat16, scaled dot product attention and left padding. Image pixel bounds are 50,176 and 351,232. With greedy decoding and a 96-token cap, we batch four images with seven conditions each when available. We reuse a vision encoding only within an exactly identical group. Matching requires the reference type plus the specified radius or exact direction. Text and app names use equality after trimming and case folding. We independently decode the saved suffix IDs and require agreement between two scoring implementations. We check IDs, termination, prompt and image bindings before aggregation. Missing rows invalidate the attempt. We never condition the primary analysis on parseability.

#### Statistical details.

Percentiles use NumPy’s default generator with seed 20261217, 20,000 samples of $n$ episode indices with replacement and linear quantiles. We average within episode before resampling. We use the same indices across contrasts in a cohort. For the family of two sign tests the relevant quantiles are 0.0125 and 0.9875. Discovery variance projected adjusted half-widths of 3.40 and 2.78 pp for E. Sensitivity tables stratify by log length, reference type, actual repetition, exact last action, argument requirement, coarse goal-word categories and fitted seed. These comparisons provide no additional confirmatory decisions.

## Diagnostics and negative results

#### Forced paths.

We rank eligible episodes by SHA-256 of `acl3-crossover|` followed by the source ID. The selected occurrences stay in place. Additional occurrences retain their original keys. We choose the absent type by hash among click, long press, open app, type and scroll after removing present types. For each query we tokenize the full chat through the candidate continuation and verify a byte round trip. Let $c$ and $d$ denote closing and continuing response token sequences and $\ell$ their common prefix length. For context $u$ we use
``` math
\begin{align*}
B(v,u)&=\sum_{j=\ell+1}^{|v|}\log P(v_j\mid u,v_{<j}),\\
L_t(u)&=B(c,u)-B(d,u).
\end{align*}
```
Only one token remained on each path for the fixed tokenizer. This was checked separately for every boundary. We score the final conditional position, with no EOS and no loss on the shared prefix. The paired logit difference gives an independent first-divergence check. For each policy and phase we also score three query pairs singly and compare multimodal positions and competing logits against the padded batch. The maximum E difference between singleton and batch log probabilities was 0.25 nats. The first-divergence difference agreed within $10^{-5}$ nats. These checks detect gross misalignment, while low-precision computation can still affect small differences.

#### Pilot challenge.

We examined 68 of the 292 eligible C episodes. The compact contrast was 1.95 \[1.56, 2.35\] nats. Spacing decreased $S_T$ by 0.91 \[0.75, 1.07\] and increased $S_H$ by 1.01 \[0.86, 1.17\]. The spaced $S_T$ itself remained positive at 1.31 \[1.05, 1.58\]. The absent T minus H control moved to 0.29 \[0.12, 0.47\]. A single space preserved the data but changed the distribution over possible suffixes. This check cautions against attributing the interaction to a specific internal process.

#### Failed cross-model interface.

An archived Qwen3.5-9B evaluation used the same 60 development episodes at two states. After correcting termination, three ordered variants tested the original instruction, explicit scalar coordinates, then additional valid examples. Valid counts in the unknown-status condition were 25, 32 and 39 of 120. The state-specific counts were 24, 27 and 31 of 120. Correct unknown-status clicks were 0, 4 and 7 of 79. At least 114 valid per condition and 24 correct clicks were required. This gate blocked downstream comparisons. We performed no additional 9B inference. The result concerns this interface and cannot establish relative model capability.

#### Execution cost.

We ran 23,450 greedy generations and scored 18,990 token paths, including 54 additional single-example checks. All 42,440 requests were retained. One O response reached the decoding cap. No missing generations, retries or new training occurred. The new runs consumed 2,598.2 task GPU seconds (0.722 GPU hours) across at most three concurrent A100 80 GB devices. Peak per-device memory was 15,548 MiB. Costs include worker loading and exclude previous studies and CPU analysis.

## Additional checks

#### Parsing and generation.

We redecoded 42,000 archived outputs across A and C and 23,450 new task proposals. The O response that reached 96 tokens was invalid and counted as an error. No E output used `event` or `kind` as a top-level key in a uniquely parsed object. The E invalid rate fell from 333/1,470 to 55/1,470 on changing $T$ to $T_{\mathrm{k}}$. Incorrect pointer proposals, including type errors, increased from 244 to 333. The absolute increase in wrong pointers cannot establish that an individual invalid response became a wrong pointer.

#### Accounting by fit.

Table 2 gives the paired changes in counts. The decomposition uses the full denominator for each fit. The change in valid errors includes incorrect action types. It need not equal the change in $V-Y$.

<div id="tab:delta">

| Fit |  $A$ | $A{-}V$ | $V{-}Y$ | $Y$ | Valid errors |
|:----|-------:|----------:|----------:|------:|-------------:|
| C1  | $-4$ |  $-177$ |        59 |   114 |          112 |
| C2  |     20 |  $-207$ |        62 |   165 |           99 |
| C3  |      3 |   $-72$ |        30 |    45 |           58 |

Changes from $T$ to $T_{\mathrm{k}}$ for 1,000 episodes in C per fit, in ascending seed order. The 324 net strict matches equal $19-(-456)-151$.

</div>

#### Sensitivity to context.

The original A data show a 9.86 pp loss for $T$ versus omission on 531 most-recent type repeats, versus a 0.07 pp gain on 469 non-repeats. In C, the direct rename gain was still 1.67 \[0.42, 2.92\] pp when the reference type was entirely absent from visible history. This last effect did not persist in E. Reference repetition and the presence of an extra occurrence of $p$ or $q$ in the probe are different variables.

We grouped E goals using the first matching set of English words associated with communication, settings, lookup and creation, followed by an unmatched category. The direct estimates ranged from 3.70 pp in communication ($n=27$) to 12.61 pp in the unmatched group ($n=193$). These word-based bins are crude descriptions of task mix. They provide no reliable tests of differences between domains.

#### Numerical audit.

For the two primary gains and their difference we checked the paired bootstrap with a second implementation. It directly gathers episode indices instead of computing a matrix of resampling weights. The four percentile endpoints agreed to within $10^{-8}$ pp per comparison in C, E, O and G. A histogram of the two signed sample sums with multiplicities allows recomputation of these intervals without retaining raw text. It cannot replace the paired records for new analyses.

#### Boundary of the negative control.

The absent type is chosen deterministically by the smallest hash of the string `absent-3|` followed by the type, a vertical bar and the source ID. A positive absent-query shift in $H$ is possible even when the record fully specifies its arguments. The absent type occupies no slot, so it cannot rule out all interactions of type frequency, slot and key. Reported $L$ values describe preferences conditional on declaring a type. They do not include the probability of producing that declaration.

## Policy and diagnostic breakdowns

Tables below preserve the denominator even when a proposal is invalid. Counts use policy–episode pairs. Confidence intervals use the episode as the resampling unit. Each row of a policy comparison uses exactly the same episodes for both inputs.

<div class="table*">

| Cohort | Input | $N$ | $A$ | $A-V$ | $V-Y$ | $Y$ | Invalid | Valid err. | $Y$ (%), 95% CI |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|:---|
| C | $D$ | 3000 | 2289 | 0 | 714 | 1575 | 0 | 1425 | 52.50 \[49.57, 55.40\] |
| C | $H$ | 3000 | 2387 | 0 | 588 | 1799 | 0 | 1201 | 59.97 \[57.13, 62.77\] |
| C | $T$ | 3000 | 2400 | 525 | 502 | 1373 | 684 | 943 | 45.77 \[43.07, 48.50\] |
| C | $H_{e}$ | 3000 | 2399 | 0 | 595 | 1804 | 0 | 1196 | 60.13 \[57.30, 62.97\] |
| C | $T_{e}$ | 3000 | 2422 | 387 | 552 | 1483 | 475 | 1042 | 49.43 \[46.67, 52.20\] |
| C | $H_{k}$ | 3000 | 2413 | 0 | 595 | 1818 | 0 | 1182 | 60.60 \[57.73, 63.43\] |
| C | $T_{k}$ | 3000 | 2419 | 69 | 653 | 1697 | 91 | 1212 | 56.57 \[53.70, 59.43\] |
| E | $D$ | 1470 | 1169 | 0 | 355 | 814 | 0 | 656 | 55.37 \[51.22, 59.39\] |
| E | $H$ | 1470 | 1236 | 0 | 274 | 962 | 0 | 508 | 65.44 \[61.43, 69.32\] |
| E | $T$ | 1470 | 1234 | 287 | 244 | 703 | 333 | 434 | 47.82 \[43.81, 51.70\] |
| E | $H_{e}$ | 1470 | 1226 | 0 | 280 | 946 | 0 | 524 | 64.35 \[60.34, 68.23\] |
| E | $T_{e}$ | 1470 | 1225 | 211 | 274 | 740 | 233 | 497 | 50.34 \[46.39, 54.22\] |
| E | $H_{k}$ | 1470 | 1227 | 0 | 285 | 942 | 0 | 528 | 64.08 \[60.07, 68.03\] |
| E | $T_{k}$ | 1470 | 1231 | 49 | 337 | 845 | 55 | 570 | 57.48 \[53.40, 61.50\] |
| O | $D$ | 900 | 453 | 0 | 227 | 226 | 3 | 671 | 25.11 \[20.67, 29.67\] |
| O | $H$ | 900 | 624 | 0 | 314 | 310 | 0 | 590 | 34.44 \[29.44, 39.44\] |
| O | $T$ | 900 | 660 | 90 | 302 | 268 | 137 | 495 | 29.78 \[25.22, 34.44\] |
| O | $H_{e}$ | 900 | 610 | 0 | 320 | 290 | 1 | 609 | 32.22 \[27.44, 37.11\] |
| O | $T_{e}$ | 900 | 642 | 78 | 303 | 261 | 106 | 533 | 29.00 \[24.44, 33.56\] |
| O | $H_{k}$ | 900 | 609 | 0 | 307 | 302 | 0 | 598 | 33.56 \[28.67, 38.56\] |
| O | $T_{k}$ | 900 | 644 | 3 | 335 | 306 | 9 | 585 | 34.00 \[29.11, 38.89\] |
| G | $D$ | 980 | 812 | 0 | 231 | 581 | 0 | 399 | 59.29 \[55.10, 63.47\] |
| G | $H$ | 980 | 813 | 0 | 286 | 527 | 0 | 453 | 53.78 \[49.69, 57.86\] |
| G | $T$ | 980 | 819 | 59 | 218 | 542 | 68 | 370 | 55.31 \[51.12, 59.49\] |
| G | $H_{e}$ | 980 | 799 | 0 | 263 | 536 | 0 | 444 | 54.69 \[50.61, 58.78\] |
| G | $T_{e}$ | 980 | 814 | 24 | 227 | 563 | 27 | 390 | 57.45 \[53.27, 61.53\] |
| G | $H_{k}$ | 980 | 797 | 0 | 263 | 534 | 0 | 446 | 54.49 \[50.31, 58.57\] |
| G | $T_{k}$ | 980 | 815 | 4 | 234 | 577 | 6 | 397 | 58.88 \[54.69, 63.06\] |

</div>

<div class="table*">

| Cohort | Seed | $g(T)$ | $g(T_{\mathrm{k}})$ | $g(T_{\mathrm{k}})-g(T)$ |
|:---|---:|:---|:---|:---|
| C | 20261125 | -7.80 \[-10.50, -5.10\] | 3.60 \[1.40, 5.80\] | 11.40 \[9.20, 13.60\] |
| C | 20261126 | -12.80 \[-15.70, -9.80\] | 3.70 \[1.50, 6.00\] | 16.50 \[14.10, 18.90\] |
| C | 20261127 | 0.40 \[-1.90, 2.70\] | 4.90 \[2.90, 6.90\] | 4.50 \[2.90, 6.20\] |
| E | 20261125 | -7.96 \[-12.04, -3.88\] | 2.24 \[-1.22, 5.51\] | 10.20 \[7.14, 13.27\] |
| E | 20261126 | -13.88 \[-18.16, -9.59\] | 1.22 \[-2.04, 4.49\] | 15.10 \[11.43, 18.78\] |
| E | 20261127 | -0.82 \[-4.08, 2.45\] | 2.86 \[0.00, 5.71\] | 3.67 \[1.22, 6.12\] |
| O | 20261125 | 6.00 \[1.33, 11.00\] | 12.67 \[8.00, 17.33\] | 6.67 \[3.67, 10.00\] |
| O | 20261126 | -1.00 \[-6.00, 4.00\] | 5.00 \[0.33, 9.67\] | 6.00 \[2.67, 9.67\] |
| O | 20261127 | 9.00 \[4.67, 13.33\] | 9.00 \[4.33, 13.67\] | 0.00 \[-2.67, 2.67\] |
| G | 20261125 | -6.53 \[-10.00, -3.27\] | 0.20 \[-2.45, 2.86\] | 6.73 \[4.29, 9.18\] |
| G | 20261126 | -1.43 \[-4.29, 1.43\] | -1.02 \[-3.47, 1.43\] | 0.41 \[-1.43, 2.24\] |

</div>

<div class="table*">

| Cohort | Type | $n$ | $g(T)$ | $g(T_{\mathrm{k}})-g(T)$ | $I(T)$ |
|:---|:---|---:|:---|:---|:---|
| C | latest | 489 | -13.70 \[-16.84, -10.63\] | 18.13 \[15.61, 20.72\] | 32.79 \[29.65, 35.99\] |
| C | earlier | 111 | -5.11 \[-12.01, 1.80\] | 11.41 \[6.31, 16.82\] | 25.53 \[19.52, 31.83\] |
| C | absent | 400 | 1.33 \[-1.50, 4.17\] | 1.67 \[0.42, 2.92\] | 9.83 \[7.58, 12.25\] |
| E | latest | 250 | -13.73 \[-18.27, -9.33\] | 15.60 \[12.00, 19.33\] | 32.67 \[28.27, 37.20\] |
| E | earlier | 59 | -12.43 \[-23.73, -1.13\] | 14.12 \[6.78, 22.60\] | 28.25 \[19.77, 37.29\] |
| E | absent | 181 | 2.58 \[-1.29, 6.45\] | 0.00 \[-2.21, 2.03\] | 7.00 \[4.05, 10.31\] |
| O | latest | 145 | 5.52 \[-0.00, 11.26\] | 5.29 \[2.53, 8.28\] | 15.86 \[11.72, 20.23\] |
| O | earlier | 59 | -3.95 \[-14.12, 5.65\] | 6.78 \[1.69, 12.43\] | 18.08 \[11.30, 25.42\] |
| O | absent | 96 | 8.68 \[3.47, 14.58\] | 1.04 \[-2.08, 4.17\] | 12.50 \[7.64, 17.71\] |
| G | latest | 250 | -3.60 \[-7.20, 0.00\] | 3.20 \[0.60, 6.00\] | 9.20 \[6.20, 12.40\] |
| G | earlier | 59 | -15.25 \[-25.42, -5.93\] | 11.02 \[4.24, 19.49\] | 11.86 \[5.93, 18.64\] |
| G | absent | 181 | -0.83 \[-4.14, 2.49\] | 1.66 \[-0.00, 3.31\] | 2.21 \[0.55, 4.14\] |

</div>

<div class="table*">

| Run | Types | $n$ | $S_T$ | $S_H$ | Difference | Absent |
|:---|:---|---:|:---|:---|:---|:---|
| P1 | all | 68 | 2.23 \[1.85, 2.61\] | 0.27 \[0.15, 0.39\] | 1.95 \[1.56, 2.35\] | -0.16 \[-0.41, 0.08\] |
| P1 | unique | 36 | 3.02 \[2.57, 3.50\] | 0.34 \[0.18, 0.49\] | 2.68 \[2.18, 3.19\] | -0.11 \[-0.43, 0.20\] |
| P1 | repeat | 32 | 1.34 \[0.92, 1.80\] | 0.20 \[0.00, 0.38\] | 1.14 \[0.69, 1.61\] | -0.22 \[-0.62, 0.17\] |
| P2 | all | 68 | 1.31 \[1.05, 1.58\] | 1.28 \[1.14, 1.43\] | 0.03 \[-0.17, 0.24\] | 0.29 \[0.12, 0.47\] |
| P2 | unique | 36 | 1.80 \[1.45, 2.16\] | 1.56 \[1.39, 1.74\] | 0.24 \[-0.05, 0.53\] | 0.31 \[0.10, 0.53\] |
| P2 | repeat | 32 | 0.77 \[0.48, 1.09\] | 0.97 \[0.81, 1.14\] | -0.20 \[-0.48, 0.07\] | 0.27 \[-0.01, 0.54\] |
| M | all | 127 | 2.48 \[2.19, 2.77\] | 0.22 \[0.12, 0.32\] | 2.26 \[1.95, 2.58\] | 0.03 \[-0.13, 0.19\] |
| M | unique | 70 | 3.42 \[3.07, 3.79\] | 0.12 \[-0.03, 0.26\] | 3.31 \[2.95, 3.67\] | 0.27 \[0.06, 0.47\] |
| M | repeat | 57 | 1.32 \[1.08, 1.58\] | 0.35 \[0.20, 0.49\] | 0.97 \[0.69, 1.27\] | -0.26 \[-0.49, -0.04\] |

</div>

## References

<div id="refs" class="references csl-bib-body hanging-indent">

<div id="ref-qwen" class="csl-entry">

<span class="nocase">Bai, Shuai et al.</span> 2025. *Qwen2.5-VL Technical Report*. arXiv:2502.13923. <https://arxiv.org/abs/2502.13923>.

</div>

<div id="ref-chen-etal-2025-guicourse" class="csl-entry">

Chen, Wentong, Junbo Cui, Jinyi Hu, et al. 2025. “GUICourse: From General Vision Language Model to Versatile GUI Agent.” In *Proceedings of the 63rd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)*, edited by Wanxiang Che, Joyce Nabende, Ekaterina Shutova, and Mohammad Taher Pilehvar. Association for Computational Linguistics. <https://doi.org/10.18653/v1/2025.acl-long.1065>.

</div>

<div id="ref-holtzman-etal-2021-surface" class="csl-entry">

Holtzman, Ari, Peter West, Vered Shwartz, Yejin Choi, and Luke Zettlemoyer. 2021. “Surface Form Competition: Why the Highest Probability Answer Isn’t Always Right.” In *Proceedings of the 2021 Conference on Empirical Methods in Natural Language Processing*, edited by Marie-Francine Moens, Xuanjing Huang, Lucia Specia, and Scott Wen-tau Yih. Association for Computational Linguistics. <https://doi.org/10.18653/v1/2021.emnlp-main.564>.

</div>

<div id="ref-lora" class="csl-entry">

Hu, Edward J., Yelong Shen, Phillip Wallis, et al. 2021. *<span class="nocase">LoRA: Low-Rank Adaptation of Large Language Models</span>*. arXiv:2106.09685. <https://arxiv.org/abs/2106.09685>.

</div>

<div id="ref-scale" class="csl-entry">

Huang, Jing, Zhixiong Zeng, Wenkang Han, et al. 2025. *<span class="nocase">ScaleTrack: Scaling and back-tracking Automated GUI Agents</span>*. arXiv:2505.00416. <https://arxiv.org/abs/2505.00416>.

</div>

<div id="ref-jumelet-etal-2024-language" class="csl-entry">

Jumelet, Jaap, Willem Zuidema, and Arabella Sinclair. 2024. “Do Language Models Exhibit Human-Like Structural Priming Effects?” In *Findings of the Association for Computational Linguistics: ACL 2024*, edited by Lun-Wei Ku, Andre Martins, and Vivek Srikumar. Association for Computational Linguistics. <https://doi.org/10.18653/v1/2024.findings-acl.877>.

</div>

<div id="ref-lee-etal-2026-dont" class="csl-entry">

Lee, Jonggeun, Woojung Song, Jongwook Han, Haesung Pyun, and Yohan Jo. 2026. “Don’t Adapt Small Language Models for Tools; Adapt Tool Schemas to the Models.” In *Proceedings of the 64th Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)*, edited by Maria Liakata, Viviane P. Moreira, Jiajun Zhang, and David Jurgens. Association for Computational Linguistics. <https://doi.org/10.18653/v1/2026.acl-long.948>.

</div>

<div id="ref-android" class="csl-entry">

Li, Wei, William Bishop, Alice Li, et al. 2024. *<span class="nocase">On the Effects of Data Scale on UI Control Agents</span>*. arXiv:2406.03679. <https://arxiv.org/abs/2406.03679>.

</div>

<div id="ref-shaping" class="csl-entry">

Liu, Yinhong, Zhili Tan, Zilin Wang, and Zhijiang Guo. 2026. *<span class="nocase">Action-Space Shaping for LLM Agents: Measuring and Mitigating Tool-Schema Bias</span>*. arXiv:2609.34971. <https://arxiv.org/abs/2609.34971>.

</div>

<div id="ref-long-etal-2025-llms" class="csl-entry">

Long, Do Xuan, Hai Nguyen Ngoc, Tiviatis Sim, et al. 2025. “LLMs Are Biased Towards Output Formats! Systematically Evaluating and Mitigating Output Format Bias of LLMs.” In *Proceedings of the 2025 Conference of the Nations of the Americas Chapter of the Association for Computational Linguistics: Human Language Technologies (Volume 1: Long Papers)*, edited by Luis Chiruzzo, Alan Ritter, and Lu Wang. Association for Computational Linguistics. <https://doi.org/10.18653/v1/2025.naacl-long.15>.

</div>

<div id="ref-odyssey" class="csl-entry">

Lu, Quanfeng, Wenqi Shao, Zitao Liu, et al. 2024. *<span class="nocase">GUIOdyssey: A Comprehensive Dataset for Cross-App GUI Navigation on Mobile Devices</span>*. arXiv:2406.08451. <https://arxiv.org/abs/2406.08451>.

</div>

<div id="ref-lyu-etal-2023-z" class="csl-entry">

Lyu, Xinxi, Sewon Min, Iz Beltagy, Luke Zettlemoyer, and Hannaneh Hajishirzi. 2023. “Z-ICL: Zero-Shot in-Context Learning with Pseudo-Demonstrations.” In *Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)*, edited by Anna Rogers, Jordan Boyd-Graber, and Naoaki Okazaki. Association for Computational Linguistics. <https://doi.org/10.18653/v1/2023.acl-long.129>.

</div>

<div id="ref-oh-schuler-2024-leading" class="csl-entry">

Oh, Byung-Doh, and William Schuler. 2024. “Leading Whitespaces of Language Models’ Subword Vocabulary Pose a Confound for Calculating Word Probabilities.” In *Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing*, edited by Yaser Al-Onaizan, Mohit Bansal, and Yun-Nung Chen. Association for Computational Linguistics. <https://doi.org/10.18653/v1/2024.emnlp-main.202>.

</div>

<div id="ref-pucci-etal-2026-patterns" class="csl-entry">

Pucci, Giulia, Ruizhe Li, and Arabella Sinclair. 2026. “Patterns of Priming in Production: Lexical, Semantic and Structural Alignment in Language Model Generation.” In *Findings of the Association for Computational Linguistics: EMNLP 2026*, edited by Hung-Yi Lee, Sunipa Dev, Jessy Li, and Desmond Elliott. Association for Computational Linguistics. <https://doi.org/10.18653/2026.findings-emnlp.1795>.

</div>

<div id="ref-sclar" class="csl-entry">

Sclar, Melanie, Yejin Choi, Yulia Tsvetkov, and Alane Suhr. 2024. *<span class="nocase">Quantifying Language Models’ Sensitivity to Spurious Features in Prompt Design or: How I learned to start worrying about prompt formatting</span>*. arXiv:2310.11324. <https://arxiv.org/abs/2310.11324>.

</div>

<div id="ref-yuan-etal-2026-quantifying" class="csl-entry">

Yuan, Han, Yue Zhao, Li Zhang, Wuqiong Luo, and Zheng Ma. 2026. “Quantifying the Impact of Structured Output Format on Large Language Models Through Causal Inference.” In *Findings of the Association for Computational Linguistics: EACL 2026*, edited by Vera Demberg, Kentaro Inui, and Lluís Marquez. Association for Computational Linguistics. <https://doi.org/10.18653/v1/2026.findings-eacl.91>.

</div>

<div id="ref-harness" class="csl-entry">

Zhao, Ji, Taiqiang Wu, Xinlei Yu, et al. 2026. *<span class="nocase">Harness Tax for GUI Agents</span>*. arXiv:2611.36377. <https://arxiv.org/abs/2611.36377>.

</div>

</div>
