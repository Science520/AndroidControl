# Finalization blocked by one source-version selection

The official finish_review.py ran in persistent ac_prepare and exited 1:

```
ValueError: Selected source version differs from edited content; choose manual_reconciliation
```

All four previously reported blockers (original tasks 1, 4, 19, 20) now pass. A different field has changed since the previous attempt: original task 5 / Project 6 task 46 now selects `use_current_source`. Its reviewed `target_boxes` differ from current Project 1 source boxes. All other fields match that current source.

**Exact correction:** Open [Project 6 task 46](http://127.0.0.1:8081/projects/6/data?task=46), select `use_submitted_working_copy`, and submit/update the annotation. The audit verified that its entire reviewed content and status exactly match the historical human-submitted Project 5 working copy. Keep the existing content and approved decision. If you instead make further content edits, select `manual_reconciliation`. No other task requires correction based on this audit.

The preceding attempt had `use_submitted_working_copy` for this task and it passed. No selection or human decision has been changed by the assistant.

## Verified state

- 20 human-submitted reviews; 0 pending drafts; 19 approved, 1 rejected (original task 2), 0 needs_review, 0 needs_context.
- All 20 reviewer identities match the original annotator (`ls_user:1`), and all use self_review.
- All 19 approved content checks pass (text, provenance, semantic confirmations, geometry). Task 2 remains correctly rejected and excluded; missing core fields on its rejected content are not errors requiring invented data.
- Source/review immutable bindings, review-data and resolution-proof hashes, and all 20 screenshot hashes pass.
- Frozen checkpoint/source-artifact hashes, reconciliation session seal, live Project 1 fingerprints and all four Project 5 resolution proofs verify.
- Projects 1, 5, 6 retain identical stable fingerprints before and after this attempt. Latest checkpoint pointer unchanged. The official failure occurs before checkpoint creation: no new canonical checkpoint or dataset.
- SQLite integrity after failure: `ok`. Consistent backup rechecked successfully.

## Backup and evidence

Backup: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T044622Z-e626a6/private/label_studio.sqlite3.backup`.

Backup SHA256: `cbc4c14273a3b522e9e5497307138bb75ff5ae2647ab3182e6d33be5d49536a9`.

Original database: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/runtime/review/state/label-studio/label_studio.sqlite3`; size at backup 4071424 bytes. Observed original-file SHA256 before the online backup: `b36d3881e5763fc964f9c160fdc8bdfa7b3d7f4843c99774ba4b21308874acdd`. The SQLite backup API provides the consistent snapshot; its private enclosing directory is owner-only.

Run: `run-20261114T044622Z-e626a6`. Evidence: `review_preflight.json`, `failure_diagnostics.json`, `database_backup.json`, `logs/finalization.log`, `finalization.exit`. Native snapshots remain in protected `private/`.

```bash
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_prepare
tail -n 80 /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T044622Z-e626a6/logs/finalization.log
cat /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T044622Z-e626a6/finalization.exit
```

Finalization exit 1 is preserved; the completed job window exited, while ac_prepare and its review service remain running. After that single selection is submitted, use a fresh timestamped attempt and the same official workflow. No bypass or alternate approval mechanism was used.
