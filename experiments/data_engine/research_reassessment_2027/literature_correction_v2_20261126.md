# Literature correction, version 2 (26 November 2026)

This file corrects the literature review of 25 November. The original is preserved unchanged as `literature_review.v1_20261125.md` (likewise `recommended_paper_proposal.v1_20261125.md`, `REPORT.v1_20261125.md`, `five_research_directions.v1_20261125.md`). The live copies of those four files now carry a one-line banner pointing here; their text is otherwise untouched. The search behind this correction is in `cross_condition/novelty_check.md`.

## How far to trust this file

The three papers that matter most (Agent-ScanKit, GUIOdyssey, AndroidControl) were read at table level by the search agent. OmniGUI and several secondary papers were read only through a page-summarising tool. I have not opened any of them myself. Every number below must be re-read against the PDF before it is cited.

## Claims in version 1 that are withdrawn

| Where | Version 1 said | Status | Why |
|---|---|---|---|
| `literature_review.md`, point 4 and area C gap 1 | Nobody was found measuring whether GUI navigation agents need the instruction; no paper reports accuracy with the instruction removed or shuffled | **Withdrawn** | Agent-ScanKit removes the instruction, removes the screen, and substitutes a wrong instruction, at inference, on AndroidControl among others |
| `recommended_paper_proposal.md`, "Why it is novel", first bullet | No instruction-blind measurement on GUI navigation data was found | **Withdrawn** | Same |
| `REPORT.md` and `five_research_directions.md`, novelty statements that repeat it | Same claim | **Withdrawn** | Same |
| `literature_review.md`, point 5 | Nobody was found crossing history with instruction granularity | **Stands, narrowed** | Still not found. But GUIOdyssey ablates history under goals, and HiconAgent removes history tokens at inference, so "history matters" is not new; only the crossing is |
| Implicit throughout | A train-condition × test-condition comparison of instruction levels would be new | **Withdrawn** | GUIOdyssey's supplementary Table 8 is exactly that for goal versus step instruction |

## The four papers to build around

**Agent-ScanKit** (Cheng et al., arXiv 2510.00496, preprint; acceptance status unknown).
- Does: for nine public fine-tuned GUI agents, removes the instruction ("visual shortcut"), removes the screen ("action shortcut"), replaces the instruction with a wrong one, and reports by action type.
- Does not: train anything, so the models differ in training data and input format; cover click, type or open_app in the removal probe (only scroll, wait, press, complete); go beyond originally-correct samples; touch history; include a screenshot-only trained model.
- Consequence for us: we cannot claim to be first to remove instructions from GUI agents or to report it by action type. Its restriction to originally-correct samples is why our report now includes that subset alongside the full sample.

**GUIOdyssey** (Lu et al., ICCV 2025), supplementary Table 8.
- Does: trains on goals, on step instructions, or on both, and tests on each. Step-trained tested on goals: 86.9 → 29.4. Goal-trained tested on step instructions: 71.3, below its own 75.8 on goals.
- Does not: include a no-instruction condition; break down by action; vary history; report seeds or intervals.
- Consequence: the B-versus-C block of our matrix reproduces a known result in direction. Note one difference worth reporting: in their table the goal-trained model does not benefit from step instructions; in ours it does (62.2 → 75.4).

**AndroidControl** (Li et al., NeurIPS 2024 Datasets and Benchmarks), Appendix E.
- Does: for one model, action-type accuracy under goal + history versus goal + history + step instruction, by action type (gaps of about 5 points for click and open_app, about 29 for navigate_back). Its train × test table leaves both cross cells empty.
- Does not: remove the instruction; isolate history; report per-action step accuracy; use pixels (its screen is an accessibility-tree text).
- Consequence: "the value of a step instruction differs by action type" is already published for this dataset.

**OmniGUI** (Henry et al., arXiv 2605.18758, preprint; summarising tool only).
- Does: has humans label each episode by how much it depends on audio/video, then removes that modality at inference and shows the labelled-critical episodes lose more.
- Does not: remove the instruction; use a learned probe; fine-tune.
- Consequence: it is the closest analogue to H5. The idea "a cheap dependency label predicts sensitivity to input removal" exists with human labels and zero-shot models. Ours would replace humans with a frozen-feature probe and test on a fine-tuned model.

## What is still not found

- A GUI policy trained on screenshots alone, used as a measured prior.
- A full matrix that includes that policy, with one backbone, one dataset, seeds and intervals.
- A separation of "information is missing" from "the prompt format changed". ScaleTrack reports that a history-format mismatch alone costs 8–11 points of success rate, so the confound is known to be large; nobody was found controlling for it.
- Goal-only versus goal + history versus step instruction on one model.
- A probe-derived dependency label tested against a fine-tuned VLM (H5).

"Not found" still means "not found by this search". The method itself (partial-input baselines, input removal at test time) is standard in NLP, VQA, vision-language navigation and robot policies, which caps how novel any framing can be.

## Revised paper framing

Version 1 proposed "input-sufficiency profiling for data-efficient GUI agents", with selection as the payoff. Two things have since removed its supports: the agreement-only control (selection by instruction dependence does not beat ordinary agreement filtering) and this correction (instruction removal is not new).

What the cross-condition experiment supports instead (details and caveats in `cross_condition/REPORT.md`):

1. **Accuracy follows the information supplied at inference far more than the information supplied in training.** A model fine-tuned on screenshots alone, given a step instruction it never saw in training, reaches 75.1%, against 85.4% for the model trained with instructions and 31.7% without.
2. **Dependence is asymmetric.** Training with less leaves the model able to use more. Training with a step instruction leaves it unable to act without one: it falls to 11% and answers "wait" nine times in ten.
3. **How information is removed matters as much as whether it is.** Replacing history with the word "none" costs 13.6 points more than deleting the field, because the model reads "none" as "this is the first step".
4. **Substitution is action-specific.** Goal + history gives the step-instruction model back 85% of the lost accuracy on typing and 75% on app opening, 27% on clicks, 4% on scrolls.

H5 (the probe link) is tested and is weak; it should not be the anchor. See the recommendation in `cross_condition/REPORT.md`.

Claims the paper must not make: first to remove instructions from GUI agents; first to cross training and test instruction levels; first to show per-action differences in the value of instructions.

Citations required for those three: Agent-ScanKit, GUIOdyssey (Table 8), AndroidControl (Appendix E). For H5: OmniGUI.
