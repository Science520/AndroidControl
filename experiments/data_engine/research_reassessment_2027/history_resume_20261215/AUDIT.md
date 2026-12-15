# What changes when the log disappears?
15 December 2026 · [Decision](DECISION.md) · [Machine results](aggregate.json) · [Additional checks](checks.json) · [Launch decomposition](decomposition.json)

## Provenance

HEAD `90a8dd3e96ef2f134b093667037449efef8d6e42`, zero commits and zero tracked research-file changes relative to the requested baseline. Three unrelated tracked files were already modified in the workspace, `experiments/gui_factory/job_status.json`, `experiments/gui_factory/logs/gpu_utilization.jsonl` and `experiments/remote_a100/run-20261113T155301Z-cd719d/REPORT.md`. They were left alone. The attached task contained only the text. A search of the repository and attachment directory found no companion script. [audit.py](audit.py) is an independent implementation. No new inference or training took place.

* [Audit inputs](audit_inputs.json) hash source files, validation rows, image bytes, all five final checkpoint manifests and their contents, recorded exposures, training configurations, native outputs and both interventions. Paths are relative to AndroidControl. The ten required B files matched the [pinned inventory](../reassessment_20261215/history_inputs.json). Goal-only predictions have new hashes. They were outside that old inventory.
* [Processor inputs](processor_inputs.json), [cohort sources](cohort_inputs.json), [web sources](web_sources.json) and [manager pins](manager.sha256) cover the additional inputs. The web digests identify returned text, including partial results and tool metadata. They cannot authenticate original PDF or model bytes. `FREEZE.sha256` pins the protocol, source code, results, local prompt batches, selection IDs and job specs. Private records and all raw outputs stay local.
* Automatic review declined an initial combined inspection that included an answer-key path and a review export. Neither was needed. The cohort exclusion uses model-input screenshots and task-definition IDs. No answer key, review export or sealed test labels were opened for this study. No Label Studio operations. The separate [Gmail experiment](../reassessment_20261215/pilot.py) represents speakers as text within one user turn and contributes no study condition or outcome.

## Population, matching and comparability

B is Qwen2.5-VL-3B-Instruct, revision `66285546d2b821cf421d4f5eb2576359d3770cd3`, with goal and up to three previous actions. Seeds are 20261125, 20261126 and 20261127, in that order below. Training used 4,000 rows twice per seed, with 764 starts. Of 286 training app launches, 284 occur at a start and two occur later. The cue is predictive, never a logical rule.

We joined each seed separately by source ID and checked one-to-one coverage, episode, contiguous step number, previous-action reconstruction, gold type and strict rescoring of each raw output. All 690 validation states in 137 episodes remained. All 45 reference launches were at step zero. I2 reproduces I1_Bm text on the 137 starts. The native and marker raw outputs and prompt lengths matched on all 411 seed–step pairs. I2's complete turn was reconstructed from the frozen trainer. Native files lack a logged text field. Both cross-condition files log their actual user text. The earliest B trainer differs by the later addition of goal-only support. Its B text agrees for every train and validation row.

|Symbol|Archive|History under the same goal|
|---|---|---|
|D|I1|whole field removed|
|N|I1_Bm|`Previous actions:` followed on the next line by `none`|
|I2|B native|numbered last three actions, or `none` at a start|
|G|separate goal-only training|no history field in training or evaluation|

[Training](../lora/train_masked.py), [builders](../cross_condition/interventions.py) and [evaluator](../cross_condition/cross_eval.py) agree on system message, image-first user turn, RGB, pixels 50,176–351,232, BF16 SDPA, batch one, greedy 96-token maximum with cache. We checked model, data, intervention, adapter and config digests, decoded-image dimensions, logged grids and calculated prompt lengths. [CPU reconstruction](compatibility.json) matched 6,210 token counts, checking 21 with the full processor. Native inference used the just-trained adapter while cross-condition inference reloaded the final save. Identical first-step outputs support reuse. Floating-point equivalence across future hardware is unverified. U versus R will run together and is the only primary pilot contrast. Report comparisons to the archived runs as secondary.

The archived parser requires one schema-valid JSON object. Pointer types must match within Euclidean distance 0.14 on normalized coordinates. Typed strings and app names use stripped casefold equality. Scroll must match direction. Invalid outputs always fail. This is a single-reference diagnostic with its own pointer tolerance.

## Reconstructed differences

For step \(i\) and seed \(s\), \(d_{is}=1[D_{is}\sim y_i]-1[N_{is}\sim y_i]\). Average over seeds, then weight steps equally within the specified subset. The count column sums \(d_{is}\) before averaging. Each of 10,000 draws resamples the 137 whole episodes with replacement and keeps every condition and seed together. Recompute numerators and denominators in each draw, using NumPy seed 20261215 and percentile intervals. These are conditional on the fitted seeds. The design is retrospective and exploratory.

|D minus N|States|Net matches|Points [95% interval]|Seed 1|Seed 2|Seed 3|
|---|---:|---:|---:|---:|---:|---:|
|All|690|+282|13.62 [9.42, 17.86]|10.43|15.80|14.64|
|Starts|137|−41|−9.98 [−16.06, −3.89]|−9.49|−10.95|−9.49|
|Launch starts|45|−46|−34.07 [−47.06, −21.43]|−33.33|−33.33|−35.56|
|Other starts|92|+5|1.81 [−3.06, 6.94]|2.17|0.00|3.26|
|Later|553|+323|19.47 [14.70, 24.45]|15.37|22.42|20.61|
|All excluding gold launches|645|+328|16.95 [12.62, 21.41]|13.49|19.22|18.14|
|Later minus starts|—|—|29.45 [21.46, 37.56]|24.86|33.37|30.10|
|Later minus other starts|—|—|17.66 [10.67, 24.71]|13.20|22.42|17.35|
|Shared-type interaction|—|—|13.63 [6.46, 20.13]|9.97|17.45|13.47|

All four proposed integer reconstructions are exact. The older [marker analysis](../reassessment_20261215/marker.py) drew only the 130 later-contributing episodes for its standalone later interval. Using that stream reproduces [14.83, 24.36]. The joint table above uses all 137 for coherent contrasts. The earlier interaction was already reported in [EVIDENCE.md](../reassessment_20261215/EVIDENCE.md).

Only click (63 first, 357 later), scroll (11, 75) and back (17, 12) have common support. Use fixed pooled weights \(w=(420,86,29)/535\). For each phase \(t\), standardize \(d_t^*=\sum_a w_a\bar d_{ta}\) before differencing. Starts yield +2.55, later +16.18. We excluded 12 draws lacking at least one needed cell, leaving 9,988 for the interaction. Early, late and uniform reference weights give +12.35, +13.89 and +15.48 points. This weakens a pure action-mix explanation. Screens, goals and phase are still associated. Sparse back and scroll strata argue against interpreting individual strata causally.

## Which proposed actions account for the change?

![Proposed main figure](figure.png)

**Figure 1.** Left, omission minus literal empty-history agreement and the shared-type interaction. Right, agreement and proposal rates on later states. Intervals resample episodes. The graph contains only archived outputs. [Vector PDF](figure.pdf) · [Rebuild](figure.py)

|Later condition|Matches / 1,659|Launch|Invalid|Wait proposals|Wrong waits|Other errors including wrong clicks|
|---|---:|---:|---:|---:|---:|---:|
|N|517 (31.16%)|534 (32.19%)|2|34|3|603|
|D|840 (50.63%)|25 (1.51%)|3|68|5|786|
|I2|1,029 (62.03%)|0|1|168|57|572|

For later states every launch misses the reference. The error partition is launch + invalid + wrong wait + other errors. The wait-proposal column is descriptive and overlaps matches. Let \(L\) denote that either output is a launch. The identity \(\bar d=\overline{Ld}+\overline{(1-L)d}\) uses the same denominator for both contributions.

|N → D|Pairs|Gain|Loss|Net points [95% interval]|Per-seed points|
|---|---:|---:|---:|---:|---|
|Launch → other|509|222|0|13.38 [9.83, 17.08]|10.31, 15.37, 14.47|
|Other → launch|0|0|0|0|0, 0, 0|
|Launch → launch|25|0|0|0|0, 0, 0|
|Neither launches|1,125|124|23|6.09 [2.89, 10.08]|5.06, 7.05, 6.15|

* Launch proposals decreased by 30.68 points [22.66, 38.65]. The 509 exits across 58 episodes became 281 clicks, 106 backs, 69 typing actions, 26 scrolls, 25 waits and two invalid outputs. Among persistent launches two changed app names.
* Launch-related pairs contribute 222/323 = **68.73%** [54.45, 82.88] of the signed gain, per seed 67.06%, 68.55%, 70.18%. This is an accounting identity conditional on post-intervention behavior. No mediation or causal mechanism is identified.
* Among 242 later states with a known initial demonstrated app launch, N proposed launches 394 times and named that app 350 times. D did so 21 and 12 times respectively. Of 373 disappearing proposals with a known initial app, 338 named it. Another 140 N and four D launches lack this reference. We never infer the foreground app from the task goal. A name match cannot establish a reset.
* Among pairs with no launches, action-type changes contribute +95 net matches and same-type changes +6. Pairs with two clicks contribute +7 [−0.17, 1.12 points], partly offset elsewhere. Overall wrong clicks rise from 343 to 497 (+9.28 points [5.66, 13.16]). This includes clicks on non-click reference steps. Calling every wrong click a localization error would overstate the evidence.
* On the 45 launch starts, D lost 46 correct proposals to non-launches and recovered zero. A blanket launch veto would sacrifice a real capability. Using N at true starts and D later gives a retrospective 53.04% overall, +1.98 points [0.78, 3.16] versus always D. This uses a replayed event position and existing predictions. Real controller reliability remains unmeasured.

## How much benefit survives?

Native minus N is 30.86 points [25.08, 36.45] later. Native minus D is 11.39 [8.02, 14.68]. Thus 189/512 = 36.91% of the apparent difference remains under deletion. Both contrasts change what the model is told. Neither answers the truthful-progress question. Full minus R is pending.

**A documented pipeline.** The [registered intervention table](../cross_condition/cross_condition_protocol.md), [supplement](../cross_condition/analyse_supplement.py), [report](../cross_condition/REPORT.md) and [per-action analysis](../cross_condition/per_action_analysis.md) explicitly compare N and D and already flag the start cue. Across all steps the native gain changes from 24.73 to 11.11 points. The ordering by action also changes. With N the measured benefit is 56.60 points for typing versus 0 for launching. With D it is 12.58 for typing versus 34.07 for launching. This is a real internal evaluation example. We found no verified external AndroidWorld failure. The [format study](../stage3/format_shift_results.md) kept content for its layout controls. Reordering cost 3.1 points overall and 28.1 on launches, leaving position sensitivity plausible.

**Separate fits.** Two usable goal-only final adapters exist (seeds 20261125–26). Both have completed 2,000-step logs and 690 predictions. Their 8,000 exposure identities and order, rank, optimizer settings and base revision match B by seed. No third completed goal-only fit was found. Goal-only scored 56.67% overall and 57.87% later. On the same two seeds B native minus G is +5.80 points [2.97, 8.63] overall and +4.43 [1.40, 7.51] later (+3.80, +5.06). B with D minus G later is −7.96 [−11.33, −4.63]. This falsifies treating omission as equivalent to training on goals alone. B native versus G changes training and inference together. No additional fit is needed for this descriptive comparison.

## Blinded qualitative check

[Selection](blind.py) used salted hash order, twelve different episodes and shuffled mixtures of four launch disagreements, five other disagreements and three reference matches from D/N. I reviewed the original goal, image and proposed action without the reference, seed or arm. I recorded [judgments](judgments.json) before opening the category mapping. One AI reviewer knew the aggregate hypothesis and quota. No human adjudication or prevalence estimate is implied.

All four launches looked redundant given visible progress, including a running search and a paused recording. Of the five other disagreements, two appeared conflicting (one proposed starting a meeting when cancellation was requested), two were uncertain and one was a plausible alternative scroll for more details. All three matches looked plausible. The task could admit several next actions and the pointer radius can credit an adjacent row. Keep all original scores. Repeat on the new arms with independent raters before a stronger interpretation.
