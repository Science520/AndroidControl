# Revised paper positioning

27 November 2026. One page; details in `revised_acl_proposal.md`, prior work in `research_novelty_audit.md` and `related_work_matrix.csv`.

**Position.** A controlled diagnostic study of fine-tuned GUI agents that asks when a context source becomes a dependency and how much of the failure under a changed input is missing information, layout shift, or learned dependency. Not a discovery that dependency exists.

**Relative to the closest prior work** (as read by the audit; to be re-checked at source):

| Prior work | What it already shows | What we add |
|---|---|---|
| GUIOdyssey, supplementary table | Step-trained model given goals collapses; goal-trained transfers better | A screenshot-only trained model as the reference; seeds and intervals; per-action analysis; history |
| Agent-ScanKit | Removing or replacing instructions on public fine-tuned GUI agents | Training input controlled, so effects can be attributed to training; a model that never saw instructions |
| "Information Abundance Paradox" (text QA) | Models tuned with context fall below models tuned without it when context is absent or conflicting | The agent case, where the fallback is the screen and not memory; a condition (goal + history) where no dependency appears |
| McKinzie et al. (multimodal) | Full train × test modality matrices with average and worst-case metrics | Same metrics reported for comparability; decomposition of the off-diagonal loss |
| AndroidControl, appendix | Per-action value of step instructions | Substitution recovery by action, tied to an audit of what each text field contains |
| OmniGUI | Human dependency labels predict modality-removal sensitivity | A negative result for a learned probe |

**One-sentence contribution, as it stands.** With training input controlled, fine-tuning a GUI agent on step instructions leaves it worse than a never-instructed model when the instruction is absent, while fine-tuning on goal and history does not; the never-instructed model follows instructions it was not trained on, including wrong ones; and the measured size of "dependence" changes by up to 14 points with how the missing input is written.

**What would make it stronger than incremental.** The format-shift control and the dose-response (proposal items 1 and 2).

**Venue fit.** An analysis paper for ACL's interpretability, evaluation or language-grounding tracks. A single-dataset, single-backbone version would be a Findings-level contribution at best; that is my judgement, not a measured fact.
