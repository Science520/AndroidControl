# Algorithm candidates and required baselines

29 November 2026. Design only; no new training launched.

| Candidate | Mechanism | Cost / concern | Decision |
|---|---|---|---|
| Ordinary SFT | Original demonstrations, native context | One pass; native control | Required |
| Random field dropout | Independently remove G/H/I at fixed probabilities | Same exposure budget; log empty masks | Required |
| Structured dropout | Balance availability masks and action classes | Established augmentation | Required |
| Conflict-aware recovery SFT | Original action on independently recoverable conflicts | Give it exactly the proposal's data and labels | Required, strongest data-only baseline |
| Conflict-aware termination SFT | ConflictGUI-style termination on verified irrecoverable conflicts | Termination differs from wait; use equal output schemas | Required comparison |
| ConflictGuard-style inference | Feasibility prompt plus conditional steering | Layer/calibration sweep; disclose backbone adaptation | Required for method claims |
| Two-pass reliability gate | Detect suspect fields, mask, decode again | Approximately two prompt passes; may learn field shortcuts | Diagnostic, weak novelty |
| Sufficiency-conditioned counterfactual recovery | Pairwise action consistency only when independent fallback is justified; sensitivity to genuine task changes | Up to two policy passes per pair; review labels costly | Smallest candidate worth falsifying |

Proceed with the last row only after a reviewed set establishes visually feasible but task-invalid alternatives, sufficient remaining context, and legitimate-change controls. Original groups and augmentation counts do not pass that gate. Match original groups, reviewed labels, image exposures, tokens and approximate compute; equal update counts alone are inadequate.

Masks, dropout, gating and corrupt-data SFT are not claimed as new. The possible contribution is a validated distinction between recoverable and unidentifiable conflict, and evidence that conditioning a small objective on that distinction beats identical-data SFT. See [prior_work_update.md](prior_work_update.md).
