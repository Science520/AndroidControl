# Annotation finalization blocked

The official `finish_review.py` ran inside `ac_prepare:finalize_035128` with the documented configuration/session and exited **1**. Exact failure:

```
ValueError: No submitted working copy for this group
```

All 20 Project 6 tasks have human-submitted annotations, no saved drafts, and reviewer `ls_user:1`, matching their original annotator. All use `self_review`. The submitted decisions are **20 approved, 0 rejected, 0 needs_review, 0 needs_context**. These are recorded UI decisions, not validated canonical approvals. No decision was changed by this run.

## Verified preservation and lineage

Projects 1 (20 tasks/20 annotations), 5 (4/4), and 6 (20/20) have unchanged stable task/annotation fingerprints after the failed attempt. The frozen pre-review checkpoint and its source-artifact hashes verify. The reconciliation session seal, current Project 1 fingerprints and all four Project 5 historical resolution proofs verify. All 20 review-data hashes, source revision bindings, resolution-proof hashes and screenshot SHA256 hashes verify. Final SQLite integrity is `ok`. `latest_checkpoint.json` is unchanged; no new canonical checkpoint was produced.

Source and final review content hashes need not be equal when the human edits content: immutable source bindings and exact selected-version comparisons are the checks. Every source/review content hash is recorded in `review_preflight.json`.

## Genuine inconsistencies requiring human correction

1. **15 tasks select `use_submitted_working_copy`, but only original tasks 4, 5, 9 and 13 have Project 5 working copies.** The invalid source selections are listed below. A source selection must accurately describe the submitted content. `use_current_source` requires an exact match to current source content and status; changed content requires `manual_reconciliation`. Do not modify original Projects 1 or 5. This report does not change any selection or approve any group.
2. **Original task 2 / review task 48:** source status remains rejected, but review_decision is approved. No explicit rejection override and no new-evidence field were submitted. Its reasons remain `target_not_visible` and `requires_changed_screen`. Keep this task excluded; personally set its review decision to rejected unless you supply genuine new evidence and explicitly change that decision. Missing content fields on this rejected task do not need to be fabricated.
3. **Original task 1 / review task 44:** only `targets_checked` is selected. The four missing semantic confirmations are `a_paraphrases_equivalent`, `b_paraphrases_equivalent`, `action_sets_distinct`, `screen_sufficient`. Confirm only statements supported by your review, otherwise retain an unresolved/rejected decision.
4. **Original tasks 4 / review 38 and 19 / review 43:** validator reports `A_source_click_outside_target_record_source_correction`. Their A target provenance is `source_action_observed`, but the original source click lies outside the submitted A box. Personally reconcile the box/provenance against the screenshot and source, or exclude the group; do not mark a source correction merely to pass validation.

No blanket repeat of all reviews is requested. Original tasks 5, 9, 11 and 13 passed the preflight source-version and content checks and need no correction based on this audit. Content-only validation passes for 16 groups, but this does not establish 16 eligible canonical groups while version/rejection checks fail. Further errors may be exposed after genuine human corrections because validators stop at the first error within a group.

## Per-task evidence

| Original task | Project 6 task | Source choice | Version/review validation | Content eligibility check | Fields differing from current source |
|---|---|---|---|---|---|
| 1 | [44](http://127.0.0.1:8081/projects/6/data?task=44) | use_submitted_working_copy | source_version: No submitted working copy for this group | all_five_human_semantic_checks_required | none |
| 2 | [48](http://127.0.0.1:8081/projects/6/data?task=48) | use_submitted_working_copy | source_version: No submitted working copy for this group; reversal of rejection lacks required evidence | language: expected exactly one choices value, found 0 controls | none |
| 3 | [49](http://127.0.0.1:8081/projects/6/data?task=49) | use_submitted_working_copy | source_version: No submitted working copy for this group | pass | none |
| 4 | [38](http://127.0.0.1:8081/projects/6/data?task=38) | use_submitted_working_copy | pass | A_source_click_outside_target_record_source_correction | target_boxes |
| 5 | [46](http://127.0.0.1:8081/projects/6/data?task=46) | use_submitted_working_copy | pass | pass | target_boxes |
| 6 | [45](http://127.0.0.1:8081/projects/6/data?task=45) | use_submitted_working_copy | source_version: No submitted working copy for this group | pass | none |
| 7 | [39](http://127.0.0.1:8081/projects/6/data?task=39) | use_submitted_working_copy | source_version: No submitted working copy for this group | pass | none |
| 8 | [50](http://127.0.0.1:8081/projects/6/data?task=50) | use_submitted_working_copy | source_version: No submitted working copy for this group | pass | none |
| 9 | [47](http://127.0.0.1:8081/projects/6/data?task=47) | use_submitted_working_copy | pass | pass | target_boxes |
| 10 | [51](http://127.0.0.1:8081/projects/6/data?task=51) | use_submitted_working_copy | source_version: No submitted working copy for this group | pass | none |
| 11 | [40](http://127.0.0.1:8081/projects/6/data?task=40) | manual_reconciliation | pass | pass | target_boxes |
| 12 | [52](http://127.0.0.1:8081/projects/6/data?task=52) | use_submitted_working_copy | source_version: No submitted working copy for this group | pass | none |
| 13 | [41](http://127.0.0.1:8081/projects/6/data?task=41) | use_submitted_working_copy | pass | pass | none |
| 14 | [42](http://127.0.0.1:8081/projects/6/data?task=42) | use_submitted_working_copy | source_version: No submitted working copy for this group | pass | none |
| 15 | [53](http://127.0.0.1:8081/projects/6/data?task=53) | use_submitted_working_copy | source_version: No submitted working copy for this group | pass | none |
| 16 | [54](http://127.0.0.1:8081/projects/6/data?task=54) | use_submitted_working_copy | source_version: No submitted working copy for this group | pass | none |
| 17 | [55](http://127.0.0.1:8081/projects/6/data?task=55) | use_submitted_working_copy | source_version: No submitted working copy for this group | pass | none |
| 18 | [56](http://127.0.0.1:8081/projects/6/data?task=56) | use_submitted_working_copy | source_version: No submitted working copy for this group | pass | none |
| 19 | [43](http://127.0.0.1:8081/projects/6/data?task=43) | use_submitted_working_copy | source_version: No submitted working copy for this group | A_source_click_outside_target_record_source_correction | none |
| 20 | [57](http://127.0.0.1:8081/projects/6/data?task=57) | use_submitted_working_copy | source_version: No submitted working copy for this group | pass | none |

## Backup

Original database: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/runtime/review/state/label-studio/label_studio.sqlite3` (4063232 bytes at backup).

Consistent SQLite backup: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T035128Z-cb64eb/private/label_studio.sqlite3.backup`.

Backup SHA256: `a83ee4973250280de838952d21be38623b6a14c5d36e2efea6cfa74490d13c9e`.

Original file SHA256 observed before online backup: `17df3a12f251fee9e28d871e5bfe585cb306cffdf5c6fb2603fd00de92d9c2f0`. A live-file checksum is observation evidence; the SQLite backup API supplies the consistent snapshot. Backup owner/group and file mode match the source; its enclosing directory is owner-only. Backup integrity and checksum were checked again after finalization failed.

## Commands and continuation

The completed job has exit status in `finalization.exit`; its finished tmux window has exited. The `ac_prepare` session and review service remain available:

```bash
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_prepare
cat /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T035128Z-cb64eb/finalization.exit
tail -n 100 /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T035128Z-cb64eb/logs/finalization.log
```

After the human corrections, use a new timestamped attempt with the same official command from `experiments/remote_a100/run-20261113T155301Z-cd719d/OPERATIONS.md`. Do not overwrite this run or change the validation policy. Phase 2 and later stages were not executed because the user explicitly requires stopping after finalization failure.
