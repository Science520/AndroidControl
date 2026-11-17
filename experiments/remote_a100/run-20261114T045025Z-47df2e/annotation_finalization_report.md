# Human review finalized

Official finish_review.py exited 0 inside ac_prepare. All 20 human reviews are submitted by the original annotator as self_review. Decisions: **19 approved, 1 rejected (Task 2), 0 needs_review, 0 needs_context**. Source-version decisions, immutable source/review bindings, historical Project 5 resolution proofs and all 20 screenshot hashes verify. No human decision was changed.

New canonical checkpoint: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/runtime/review/checkpoints/checkpoint-20261114T045045.504734Z-0a197b`  
Checkpoint ID: `6d37189251d73eaa51bd217f6f803b0a7525dfc0a2f108c7bddae7fa9dda36bb`.

The approved-only collector used this new checkpoint and retained 19 structurally valid groups / 76 instructions. Task 2 exclusion reasons are recorded verbatim in `dataset_verification.json`; its review_decision is rejected. Synthetic Projects 2 and 3 are excluded. Source drift for originals 4, 5, 6, 9, 13 remains explicitly bound to the reconciled historical/current versions; no source was overwritten.

Source/review content hashes and chosen source versions for every task are in `review_preflight.json`. The exact source bindings and review snapshots are in the new checkpoint. Official frozen audit: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/review-completed-20261114T045049.848086Z-fe24c6/audit`. The audit and dataset seals were independently verified after collection, and the copied dataset under this run has the same seal.

Projects 1, 5, 6 retain identical stable annotation/task fingerprints before and after finalization. SQLite integrity is ok. Consistent backup: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T045025Z-47df2e/private/label_studio.sqlite3.backup`; SHA256 `a2c8ca297ca25c3fcba32e95fdbc0833d552423f26973ad1c2be051acc62b0b7`. The latest-checkpoint pointer and session finalization receipt were advanced by the official workflow; previous checkpoints and failed runs remain intact.
