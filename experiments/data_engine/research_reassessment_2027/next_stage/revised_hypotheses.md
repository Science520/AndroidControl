# Revised hypotheses

27 November 2026. Rewritten after the novelty audit (`research_novelty_audit.md`), the cross-condition matrix and the wrong-instruction run. Each hypothesis states what is already published, what our data say, and what would refute it.

## What changed

The original H1–H3 asked whether richer training context creates dependency, whether it buys capability or only native-condition performance, and whether transfer is asymmetric. The audit reports that all three are established in general form outside GUI agents (text question answering, multimodal classification, robot policies), and that the asymmetry between goal-level and step-level training is already stated for mobile GUI agents in GUIOdyssey's own supplementary table. Those cannot be the paper's claims. I have not read these papers myself; the audit's reading must be re-checked at source before citation.

The audit also reports that the sign of the effect is not universal: several studies find richer training context harmless or helpful when absent at test. Our own matrix contains both outcomes. That contrast is the part that is not explained in the literature the audit found.

## H1′ Dependency is conditional on the kind of context, not on its amount

**Claim.** Fine-tuning with a context source creates inference-time dependency to the extent that the source alone determines the action. A step instruction nearly does; a goal with history does not.

- Already published: that dependency can arise at all; that models trained with a modality can fall below models that never had it.
- Our evidence: with no text, the step-instruction model is 15.0 points below the screenshot-only model on the identical prompt (−19.2 to −11.0); the goal + history model is level (−1.1, −4.5 to 2.2). Two points on the curve.
- Would refute it: a training condition whose context is as decisive as a step instruction but leaves no deficit; or goal + history showing a deficit once trained longer.
- Needed: a dose-response. Vary the share of training examples that carry the step instruction (0, 25, 50, 75, 100%), and add the standard "goal + step instruction + history" condition.

## H2′ The off-diagonal loss has three separable parts

**Claim.** When a model is given an input other than the one it trained on, the loss is the sum of information that is truly missing, a response to an unfamiliar prompt layout, and dependency learned in fine-tuning; and these can be measured separately.

- Already published: each part in isolation, in different fields. The audit found no GUI study, and no general study, that separates all three.
- Our evidence: information (typing and app opening are at 0–9% without text for every model); learned dependency (the 15-point deficit above); encoding of absence (`none` versus a deleted field differ by 4 to 14 points, with a mechanism visible in the predictions). Missing: a layout-only change with information intact.
- Would refute it: a layout-only change costing as much as removing the information, which would make the "dependency" a format artefact.
- Needed: a format-shift control (renamed or reordered fields, same content) on the existing checkpoints. Inference only.

## H3′ A model that never trained on instructions follows them; a model trained on them learns when not to

**Claim.** Instruction-following in these agents is inherited from the base model, and what fine-tuning on instructions adds is dataset convention and an applicability check, not the ability itself.

- Already published: that fine-tuned GUI agents follow or ignore wrong instructions to varying degrees (public checkpoints, training not controlled).
- Our evidence: the screenshot-only model follows a wrong instruction's action type 61% of the time and its app name or typed string over 90% of the time when it does; the step-instruction model does the same and, when the instructed click target is not on screen, answers "wait" 73% of the time against 10%.
- Would refute it: a different backbone whose screenshot-only adapter ignores instructions.
- Needed: a second backbone, or the same test on GUIOdyssey.

## H4′ Substitutability follows redundancy in the data

**Claim.** One context source can stand in for another exactly where the data carry the same information in both, and this is predictable from a text audit before any model is trained.

- Already published: per-action differences in the value of step instructions on AndroidControl.
- Our evidence: goal + history recovers 85% (typing) and 75% (app opening) of the loss, 27% (click), 4% (scroll), 0% (back); the goal contains the typed string in 52 of 53 steps and the app name in 39 of 45, and no word for scroll or back in any.
- Would refute it: a dataset where the audit predicts redundancy and substitution still fails. GUIOdyssey is a test: there the typed string is in the goal only 38% of the time.

## Dropped

- **Original H1–H3 as discoveries.** Established elsewhere.
- **H5 (probe predicts sensitivity).** Tested; weak. Kept as a reported negative result.
- **"Inference input matters more than training input" as a finding.** The audit found it stated in prose elsewhere. Our variance split (86 / 5 / 9) can be reported as a measurement, not a claim.
