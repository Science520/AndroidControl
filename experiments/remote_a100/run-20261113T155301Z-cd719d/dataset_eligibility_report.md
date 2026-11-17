# Approved-only dataset eligibility

Human-approved groups: **0**. Groups in the prepared dataset: **0**. Groups actually evaluated: **0**. Twenty original pilot groups are excluded; see `audit/exclusions.jsonl` and `audit/status_by_group.csv` for each reason.

The existing `exporter.collect` and pilot dataset builder were reused. Current source/historical proof hashes, review-data bindings, reviewer identity, explicit source-version decisions, original rejection protection, content validity and screenshot integrity are enforced before eligibility. No automatic approval occurred. Four Project 5 draft resolutions cannot grant eligibility.

Files under `dataset/`: `model_inputs.jsonl`, `groups.evaluator_only.jsonl`, `ground_truth.evaluator_only.jsonl`, `dataset_manifest.json`, and `artifact_manifest.json`. The empty JSONL files represent zero eligible groups, not zero accuracy. Every one of the 20 review screenshots was verified against its original hash, although none entered evaluation.

The model interface remains restricted to original screenshot and one instruction. IDs are external bookkeeping. Boxes, click points, source goal/action, accessibility trees, siblings, notes and review information are evaluator-only. Semantic checks represent human judgments; the software cannot independently prove semantics.

After personal review, create a fresh canonical checkpoint and a new append-only dataset run. Never modify this empty snapshot to make it appear approved.
