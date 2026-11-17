# Annotation reconciliation

20 source groups; four valid Project 5 submissions (annotation IDs 23–26) remain bound to their original frozen sources. They are not approvals. All original records and historical files were preserved; 7374 original file hashes were rechecked with zero changes.

The copied database is newer than the earlier November 13 audit: source statuses are 19 submitted and one rejected. Drift against the frozen session now affects tasks 4, 5, 6, 9, 13. Task 5 adds notes and its old native draft 24 is absent from current Project 1; it remains preserved in the historical session. Task 4 differs in notes/status/boxes; task 6 in confidence/semantic checks; task 9 in status/boxes; task 13 in confidence/notes/semantic checks. Exact values, timestamps and hashes are in `audit/source_drift.json` and `audit/draft_resolutions.json`.

The original workflow intentionally refuses drift. The new `pilot-source-reconciliation-v2` session embeds the immutable historical session and separately snapshots current originals. Each proof binds the current source fingerprint, historical source, historical resolution, and editable baseline. It does not transfer old approval or silently merge fields. All 20 new tasks require a personal source-version choice, reason, self_review type and review decision. Exact-version choices must match edited content; any change requires manual_reconciliation. Original rejections require explicit new evidence before a different decision can enter the collector.

Project 6: http://127.0.0.1:8080/projects/6/data/
New session: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/runtime/review/state/pilot_reviews/source-reconciliation-20261113T160734.536019Z-d549a4`
Pre-review checkpoint: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/runtime/review/checkpoints/checkpoint-20261113T160743.949317Z-2b6496`
Checkpoint ID: `672b328bdf522fcdf978046c1dca09c6f97ed6a89b84f1169bcf15265c326c7a`

API verification: 20 tasks, zero human review submissions; all original screenshots served with matching SHA256; original Projects 1 and 5 fingerprints unchanged. Review form choices were parsed and checked. Browser layout/edit/submit interaction was not tested. Source-version choices and semantic resolution remain pending human review. Task 2 source remains rejected (review task 48); no decision was entered on the user's behalf.

A post-review canonical checkpoint must be created using `finish_review.py` only after every task has a human decision. The current pre-review checkpoint is not a completed approval checkpoint.
