# Annotation finalization: four source-version selections remain

The official `finish_review.py` ran in a new persistent ac_prepare window and exited 1:

```
ValueError: Selected source version differs from edited content; choose manual_reconciliation
```

All 20 reviews are submitted, with no pending drafts. Decisions are **19 approved, 1 rejected, 0 needs_review, 0 needs_context**. All reviewers match original annotator `ls_user:1`, and all reviews use `self_review`. Original Task 2 / Project 6 task 48 is now correctly rejected; it remains excluded. All 19 approved reviews pass the existing content validator (text, provenance, semantic flags, geometry). This is not yet a canonical approved group count because four source-version selections remain invalid.

The remaining corrections affect source-version metadata only. Keep your current reviewed content and actual review decisions. In Project 6, personally select the value below and submit/update each annotation. Do not change Projects 1 or 5, and do not repeat the other reviews.

| Original task | Project 6 task | Current source-version selection | Difference from selected version | Selection matching current reviewed content |
|---|---|---|---|---|
| 1 | [44](http://127.0.0.1:8081/projects/6/data?task=44) | `use_current_source` | semantics | `manual_reconciliation` |
| 4 | [38](http://127.0.0.1:8081/projects/6/data?task=38) | `use_submitted_working_copy` | notes, target_origin_a | `manual_reconciliation` |
| 19 | [43](http://127.0.0.1:8081/projects/6/data?task=43) | `use_current_source` | notes, target_origin_a | `manual_reconciliation` |
| 20 | [57](http://127.0.0.1:8081/projects/6/data?task=57) | `use_submitted_working_copy` | No Project 5 working copy exists | `use_current_source` |

`manual_reconciliation` records that you edited the source content, including semantic confirmations or provenance. `use_current_source` requires exact agreement with the current source content and status. Task 20 matches that current source exactly and has no Project 5 working copy.

## Preservation and verification

- Consistent SQLite backup: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T043207Z-64999e/private/label_studio.sqlite3.backup`.
- Backup SHA256: `4e0c8de5edd6ed39a094f19629c0098cd828e86dda2db21742e5ade12bed90c2`.
- Original database: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/runtime/review/state/label-studio/label_studio.sqlite3`; size at backup 4071424 bytes; observed pre-backup file SHA256 `2f7864c6206b8bf75d20bb7122a35566d3ebeabdb67a9ef940eda721feaf2e3e`.
- Backup integrity and SHA256 verified; source SQLite integrity `ok` after finalization failure.
- Projects 1, 5 and 6 retain identical stable task/annotation fingerprints before versus after this attempt.
- All 20 screenshot hashes, review-data hashes, source revision bindings and resolution-proof hashes verify. Frozen checkpoint/source artifact hashes, session seal, current Project 1 fingerprints and all four Project 5 historical resolution proofs verify.
- Latest checkpoint pointer is unchanged; the failure occurs before checkpoint creation. No new canonical checkpoint or approved dataset was created. Task 2's rejected content is not required to satisfy core dataset fields.
- No decisions, content, original annotations or previous attempts were changed. No GPU processes or sessions were stopped. No download, inference or training was launched.

## Evidence and commands

Run: `run-20261114T043207Z-64999e`. Logs contain timestamps and runner PID; `finalization.exit` records exit 1.

```bash
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_prepare
tail -n 80 /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T043207Z-64999e/logs/finalization.log
cat /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T043207Z-64999e/finalization.exit
```

The failed job's window exited normally; ac_prepare and its review service remain available. After these four human selections are submitted, use a new timestamped attempt and the same official finalization command/configuration/session from OPERATIONS.md. No alternate approval workflow or validation bypass is authorized.
