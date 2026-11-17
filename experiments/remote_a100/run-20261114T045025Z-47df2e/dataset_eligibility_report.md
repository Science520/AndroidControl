# Approved evaluation dataset

19 approved groups, 76 instructions, 15 unique episodes and 19 unique screenshots. Task 2 is rejected and absent. Canonical checkpoint `6d37189251d73eaa51bd217f6f803b0a7525dfc0a2f108c7bddae7fa9dda36bb`; dataset ID `78d0c1f0297e1674564c5482c878771ac3a19ea60e5149de4ee3341b9ca48816`.

Artifacts in `dataset/`: `model_inputs.jsonl`, `groups.evaluator_only.jsonl`, `ground_truth.evaluator_only.jsonl`, `dataset_manifest.json`, content-addressed screenshot PNGs and `artifact_manifest.json`.

Every input payload contains exactly `raw_screenshot` and one `current_instruction`. The separate example_id is bookkeeping only: runtime.infer passes only image path and instruction into backend.predict. A/B identifiers, ground truth, targets, original goal/action, accessibility tree and other variants are not passed to the model. Evaluator labels remain in separate files. Native processor/model execution has not yet been smoke-tested.

All 19 exported image byte hashes verified; all 20 review source screenshots also verified. Dataset and audit seals pass. All four variants remain in one group; episode and exact-image overlap checks pass for each proposed split. Existing native input validation and the approved-only collector were reused, without an alternate approval mechanism.
