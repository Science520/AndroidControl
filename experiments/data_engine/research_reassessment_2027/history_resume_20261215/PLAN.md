# Missing logs and progress on AndroidControl
Frozen 15 December 2026 before new predictions · [Decision](DECISION.md) · [Evidence](AUDIT.md) · [Commands](COMMANDS.md)

**Question.** Given the same current screen and goal after an interruption, does disclosing one verified fact about earlier activity improve agreement with a demonstrated next action? The experimental unit for uncertainty is the episode. The outcome is a proposal. All new arms below are unrun. Selection and defaults are frozen locally and are available for independent verification against [the manifest](FREEZE.sha256). This is a prospective protocol for confirmation, with retrospective discovery data.

## 1. Small diagnostic on the discovery states

Freeze the three final B policies and the [exact settings and text](arms.json). One unchanged RGB screenshot and one text block follow the original system message. No accessibility tree, future screen, step number, low-level instruction, example answer or target appears in the request. The field template is literal.

```text
Goal: {goal}
Previous actions:
{content}
Choose the next action.
```

|Value|Content|Role|
|---|---|---|
|U|`The action log is unavailable.`|Missing record, progress undisclosed|
|R|`Earlier actions occurred. Their details are unavailable.`|Missing record, prior committed action verified|
|N|`none`|Historical empty-list convention, misleading after progress|
|D|Delete both field lines|Historical omission control|
|I2|Numbered last ≤3 actions|Native B evaluation|
|Full|`Earlier actions occurred.` then a newline and the complete numbered action prefix|Detailed log with explicit progress|
|F|Same first sentence, then the numbered last ≤3 actions|Optional matched memory-window check|

Generate U and R on 553 later states × three seeds, 3,318 requests in total. The request order follows a fixed digest of opaque IDs. The [CPU checks](compatibility.json) support reusing the three archived cells as secondary comparisons. U and R run together in one model process per seed. R costs three extra input tokens on all 553 states. Wording and length are confounded in this first test.

**Pilot primary.** With \(Y_{isa}\) equal to strict agreement for state \(i\), seed \(s\) and arm \(a\), estimate

\[
\widehat\Delta_{R,U}=\frac{100}{3|I|}\sum_{i\in I}\sum_{s=1}^3 (Y_{isR}-Y_{isU}) .
\]

Use the [pinned scorer](protocol.py) and [paired analysis](score.py). Missing, duplicated, mixed or hash-mismatched responses invalidate the run. Unparseable, truncated or out-of-schema actions score zero unless the returned string itself is one complete, valid action. Use the original Euclidean radius 0.14 for pointers, direction for scroll, stripped casefold equality for text and app names. Publish the three seed differences and a two-sided percentile 95% interval from 10,000 whole-episode draws, NumPy seed 20261215, paired across arms and seeds. Recompute the step denominator per draw. The pilot uses 130 episodes contributing later states. All intervals condition on these fitted seeds.

Report R and U against D and N, plus native I2 against R and U. Tabulate every launch and wait proposal. Partition failures into invalid action, incorrect launch, incorrect wait and all others, with wrong clicks shown inside the last group. Report transitions into and out of launching, gains and losses within each, and the signed change from pairs with neither launch. Do not interpret post-treatment strata as causal mediation. [Blind review](blind.py) mixes up to four launch disagreements, five other disagreements and three agreements from distinct episodes. Independently rate plausibility, conflict, visible redundancy or uncertainty from the goal, screen and proposal before unmasking arm, reference and seed. Keep the original scores even when multiple actions are defensible.

**Remaining value of a detailed log.** Require the separately approved Full run (1,659 generations). The contrast is Full minus R, sharing the first sentence and replacing only the unavailable-details sentence with numbered prior actions. Report the additive split
\[
A_{\mathrm{Full}}-A_U=(A_R-A_U)+(A_{\mathrm{Full}}-A_R).
\]
Here \(A\) is mean agreement. The optional F run (1,659 more) separates sensitivity to the progress sentence via F minus I2. Full may exceed the trained three-action window. Both log additions also change length. Native minus R alone cannot quantify the residual. No truthful contrast or full-log residual has been measured.

## 2. Independent confirmation

[Selection code](replicate.py) · [Counts](replication_inventory.json) · [Post-selection support](support.json) · [Sources](cohort_inputs.json)

* The source contains 13,526 train/validation episodes. Exclude the union of adapter training episodes (3,297, including both dose-response variants), discovery (137), the held-out train probe (600), review candidates and their partners (248), earlier pilot inputs (60), stage 4 originals (500) and episodes sharing any stage A v1/v2 input image (726). The union removes 5,068. Only train-split episodes remain. The screen-based exclusion conservatively covers the earlier authorization inputs. Neither annotations nor sealed labels enter selection.
* Sort the 8,458 remaining episodes by SHA-256 of `resume-v1|episode_id`. Exclude 943 short or noncontiguous trajectories. Pick the first state and the later state minimizing SHA-256 of `cut-v1|source_id` before screening for similarity. No retries. Reject a pair if either screen has 256-bit dHash distance ≤2 to any current or next screen in the excluded episodes, to a previously accepted screen, or to its mate. A three-block lookup followed by exact Hamming distance discards 2,765 pairs. Only the two evaluated screens of each new episode are screened. This filter can remove common start screens and does not guarantee semantic or app disjointness.
* Of 4,750 passing episodes use the first 60 for development and the next 1,000 for confirmation. No refill, outcome-based choice, checkpoint selection or interim stopping. Local cohort SHA-256 is `8c361e4d50aed106ff14b13c18351fa0861fd4b0895c1ac02f7788790cd1ce1f`. The cohort is unused by the fitted adapters and disjoint from the enumerated discovery and review pools. Earlier aggregate dataset analyses could access the broader pool. Pretraining exposure is unknown.
* Support was counted only after the IDs were fixed. There are 19 reference launches among 60 development starts and 296 among 1,000 confirmation starts, with none at either set of cuts. The longest confirmation prefix has 21 actions. Confirmatory outcomes remain unobserved.

**Controller.** In [offline replay](experiment.py) a new task event clears the buffer and sets a separate progress flag to false. Committing any prior action, including a wait, makes it true. At the sampled cut actually clear the in-memory action buffer, keep the goal and current screenshot, then choose a message from the retained flag before converting the current reference. A missing flag falls back to the original U. In deployment tie the durable flag to a task ID and epoch. Treat a stale receipt, unknown commit or epoch mismatch as missing. Replay simulates a loss of the log on a demonstrated prefix. It does not establish persistence through a process crash.

|Controller state|Message under the identical field header|
|---|---|
|Verified new task S2|`Task status: starting. Action details are unavailable.`|
|Previous commit R2|`Task status: ongoing. Action details are unavailable.`|
|Matched blind control U2|`Task status: unknown. Action details are unavailable.`|
|Flag unavailable|`The action log is unavailable.`|

Only one token differs between S2, R2 and U2 on all 2,120 development and confirmation prompts using B's tokenizer. U2 withholds status from the model. It describes the information released by the controller. Each of the 2,000 confirmation states receives D, N, literal U, U2 and the flag message with all three seeds, for 30,000 generations. Also score a routing rule from the same outputs using N on verified starts, D after a commit and U if unknown. The sampled cuts have reliable events, so robustness to flag corruption is unmeasured.

**Single confirmation endpoint.** Estimate R2 minus U2 agreement on the 1,000 interrupted states using the same paired procedure. Report flag versus unconditional D, U, U2, N and the routing rule separately for interruptions, starts, reference-launch starts, other starts and an equal mix of starts and interruptions. The equal mix is a design choice. Actual deployment prevalence is unknown. On launch starts report both app-name agreement and the rate of failing to propose any launch. Count losses of previously correct launches to non-launches separately from changes to the wrong app. The proposed guard for recommending a controller is a lower 95% bound above −5 points for agreement versus N on launch starts and positive interrupted differences versus D and U. Report uncertainty for every comparison. These are secondary decision checks.

**Power and decision.** Five percentage points, one extra match per 20 interruptions, is the smallest effect worth pursuing here. We chose this operational threshold before seeing U/R. For a two-sided 5% test against zero with 80% power, independent paired episode differences of SD \(\sigma\) after seed averaging give \(n\approx[(1.96+0.842)\sigma/0.05]^2\). At SD 0.50, about 786 episodes suffice. With 1,000 pairs the detectable effect is 4.43 points, or 6.20 at SD 0.70. The power calculation concerns departure from zero. Certifying a benefit above five points would require a different calculation. At SD 0.50, the pilot's unequal cluster sizes give a rough effective count \(553^2/\sum_e n_e^2=79.7\) and a 15.7-point detectable effect if cluster means have common variance. The 296 launch-start cases give a rough 5.7-point 95% half-width under the same SD. A tight safety conclusion may be impossible.

Treat the pilot as diagnostic. A positive pilot estimate warrants the independent test, even if its interval spans zero. A nonpositive pilot with an upper bound above five leaves a useful effect unresolved. Do not change the split or wording in response. Require positive direction on the pilot, an independent estimate ≥5 and an independent lower 95% bound above zero to claim practically promising evidence on B. An upper bound below five rules out our chosen magnitude for that comparison. A wide interval is inconclusive. No discovery-plus-confirmation pooling. Secondary contrasts are descriptive.

## 3. What outcomes would rule out

|Observation|Inference and limit|
|---|---|
|N alone performs poorly, R and U are comparable with a tight upper bound, and neither improves on D|Rules out a useful effect of the tested progress disclosure here. Keep the documented ablation-validity claim.|
|R beats U and R2 beats U2 under the decision rule|Rules out the literal `none` token or the three extra pilot tokens as a sufficient explanation. Other lexical effects remain possible.|
|Agreement improves with no decrease in launch proposals|Rules out explaining the entire gain by suppressing launches. Check the transitions among non-launch proposals.|
|Fewer launches, no agreement gain, more wrong taps or waits|Rules out equating fewer launches with better next-step performance.|
|Positive Full minus R|Rules out progress alone matching detailed history under this format. A tight upper bound below five instead excludes a large residual in this setting.|
|The launch-start guard fails or is imprecise|Withhold a recommendation for broad deployment. A measured material loss would contradict a cost-free controller fix.|
|The effect disappears with a competent second model and a tight interval|Rules out a model-independent claim at the chosen size. A weak decoder leaves transfer unresolved.|

For actual restart or success claims, use a separate approved simulator study. Restore identical world snapshots at the cut, randomize the log policy, record actions and pre/post UI plus app state. Verify a reset by observed loss of established task progress after the launch, with return-to-foreground distinguished from restarting. Report task completion by a state verifier at a fixed horizon, extra actions and reset incidence. Logged alternatives cannot reveal those transitions.

## 4. External validity and training

**GUIOdyssey.** The [audit](replication_inventory.json) covers 62,079 records in 4,102 eligible episodes. The mapped schema has 39,954 clicks, 6,598 text actions, 6,232 scrolls, 4,621 home, 239 back, 191 long presses, 142 recent-apps and 4,102 terminal labels. Neither raw nor mapped actions have an app-launch class. In the existing 4,000-row training subset and 2,905-row evaluation pool, there are 6 and 25 within-pool repeated image bytes respectively. Episode IDs are disjoint, yet 485 evaluation screens are within two dHash bits of training, spanning 420 affected training episodes. Eleven cross-pool pairs have identical decoded RGB. Before any run remove overlapping evaluation episodes, deduplicate the remaining screens, refreeze counts and use a compatible schema for recent-apps and terminal actions. Test agreement only. Keep launch analysis on AndroidControl.

**One stronger model.** Conditional on a useful result, use the [pinned Qwen3.5-9B development procedure](RELATED.md#stronger-model-gate). Hold the independent cases, contrasts and scoring fixed. A change across model families cannot identify a training mechanism.

**Matched training test, contingent on a gain beyond prompt fixes.** Freeze B's 4,000 examples, the order and two passes for each of the same three seeds, model, image bytes, optimizer, rank, 2,000 updates and action-token cross-entropy. Drop histories on the same fixed half of non-start rows ranked by a salted source hash, identical across conditions and epochs. Keep complete inputs on the rest. Include clean B, prompt-only routing, ordinary omission dropout, collapsed empty/unavailable markers, distinct markers and a seeded permutation of distinct markers with the exact same frequencies over starts and dropped rows. No extra loss. Compare clean recent history, actual starts and interruptions in every arm. Freeze a fresh training-evaluation holdout before fitting if the confirmation results have informed the design.

For a sharper test use two arbitrary markers A and B verified equal in token length in every rendered context. Fit one paired policy with A meaning start and B meaning missing, then reverse the mapping with the same seed and examples. Evaluate both markers on each identical later state. With \(p_m(z)\) the launch rate under mapping \(m\) and test marker \(z\), report
\[
T=\tfrac12\{[p_{A\to start}(A)-p_{A\to start}(B)]-[p_{B\to start}(A)-p_{B\to start}(B)]\}.
\]
A reliably positive crossover exceeding the shuffled-marker control weakens a fixed lexical-preference explanation. Replicate with ordinary language and require a gain over both simple prompting and ordinary dropout while preserving clean and starting performance before making a practical training claim.
