# Revised ACL 2027 proposal

27 November 2026. Supersedes `recommended_paper_proposal.md` and the framing in `literature_correction_v2_20261126.md`. Deadline: ARR, 4 January 2027.

## The question, restated

The directive's question was: does training with richer context improve general capability, or create a dependency that makes the agent less adaptable? **As a general question it is already answered in the literature the audit found** (text QA, multimodal learning, robot policies), and the goal-versus-step asymmetry is already stated for mobile GUI agents. A paper claiming to discover it would not survive review.

What is not explained there, and what our data speak to: **when** fine-tuning creates dependency and when it does not, and **how much** of an agent's failure under a changed input is missing information, prompt-layout shift, or learned dependency.

## Working title

When Does Context Become a Crutch? Decomposing Input Dependence in Fine-Tuned GUI Agents

## Claims the evidence supports now

One backbone, one dataset, three seeds, 690 validation steps.

1. **Dependency is conditional.** With no text, the model trained on step instructions is 15.0 points below a model that never had text (−19.2 to −11.0); the model trained on goal + history is level with it (−1.1, −4.5 to 2.2).
2. **It has a behavioural signature.** The step-instruction model without its instruction answers "wait" about 90% of the time, although "wait" is 6.5% of its training labels.
3. **Instruction-following is inherited; fine-tuning adds an applicability check.** A model never trained on instructions gains 43 points from one and follows a *wrong* one's app name and typed string over 90% of the time. The instruction-trained model follows wrong instructions too, but answers "wait" to 73% of click instructions whose target is not on screen, against 10%.
4. **How absence is encoded changes the measurement.** Writing `none` in a field costs 4 to 14 points more than deleting the field, because the model reads the marker (for history: as "the task is starting").
5. **Substitution follows redundancy in the data.** Goal + history recovers 85% of the lost accuracy for typing, 75% for app opening, 27% for clicks, 4% for scrolls, matching where the goal text carries the same information.

## Claims that must be removed

- First to remove instructions from GUI agents, to cross training and test instruction levels, or to show per-action differences in the value of instructions.
- That richer training context creates dependency, stated as a discovery or as general.
- That inference input matters more than training input, stated as a finding.
- That the transfer asymmetry is new.
- Anything resting on H5 (the probe).
- Any cross-dataset or cross-model generality. Nothing has been replicated.

## What is still missing for a submittable paper

In order of how much the central claim depends on it:

| # | Experiment | Tests | Cost |
|---|---|---|---|
| 1 | Format-shift control on existing checkpoints | whether "dependency" is a layout artefact (H2′) | about 3 GPU-hours, inference |
| 2 | Dose-response: step instruction present in 50% of training examples (then 25%, 75%) | whether dependency scales with exposure, and the remedy (H1′) | 11–12 GPU-hours per level |
| 3 | Standard low-level condition (goal + step instruction + history) | whether C is an unusual condition | 11–12 GPU-hours |
| 4 | GUIOdyssey matched replication | whether the conditional pattern holds on a second dataset | 31–36 GPU-hours |
| 5 | Untuned base model row | reference for "below the base" | about 1 GPU-hour |
| 6 | Second backbone | whether inherited instruction-following is general | needs a model download; not authorised |

Items 1, 2 and 5 are the minimum. Without item 1 the central claim is open to the objection that the deficit is a prompt-format effect. Without item 4 or 6 the paper is a single-setting study and must say so in its title and abstract.

## Schedule to 4 January

| Week | Work |
|---|---|
| 27 Nov – 3 Dec | Items 1 and 5 (inference only). Item 2 at 50%. Re-read the ten most relevant prior papers at source and fix citations |
| 4 – 10 Dec | Item 3. Item 2 at 25% and 75% if item 2 at 50% shows a graded effect. Decide on item 4 |
| 11 – 17 Dec | Item 4 (GUIOdyssey Tier 1), or stop at one dataset and narrow the title |
| 18 – 24 Dec | Analysis freeze. One sealed test evaluation per dataset, once. Figures and tables |
| 25 Dec – 3 Jan | Writing; limitations section; reproducibility package |

GPU cost of items 1–5: about 70–80 GPU-hours, roughly 20–24 hours of holder downtime spread over three weeks.

## If the missing experiments go the wrong way

- Format-shift control costs as much as removing the information: the dependency claim falls. The paper becomes a measurement paper about how absence is encoded and how wrong text is handled, which is thinner.
- No graded effect in the dose-response: H1′ is unsupported; report B versus C as an observation only.
- GUIOdyssey shows no deficit for C: report the dataset difference. Its step instructions are generated from the answer, which is a candidate reason, and that would itself be a finding about what kind of instruction creates dependency.

## Honest assessment

The central question as originally posed is not novel. A narrower paper is defensible: a controlled decomposition for GUI agents with a boundary condition the general literature leaves unexplained. It is currently supported by two training conditions on one dataset, which is not enough. Items 1 and 2 decide whether it is a paper.
