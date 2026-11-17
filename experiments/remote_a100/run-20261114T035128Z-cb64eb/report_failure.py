import sqlite3
from pathlib import Path
from androidcontrol_annotation.io import Config,read_json,write_json,file_hash,now
from androidcontrol_annotation.annotations import select_annotation,choice,text,SEMANTIC_FLAGS,multi
from androidcontrol_annotation.pilot_review import fingerprint,saved_annotation
from androidcontrol_annotation.source_reconciliation import content_fields
from androidcontrol_annotation.service import native_tasks
out=Path(__file__).resolve().parent
cfg=Config('experiments/remote_a100/runtime/review/config.yaml')
pre=read_json(out/'review_preflight.json'); snapshots=read_json(out/'private/project_snapshots.json'); backup=read_json(out/'database_backup.json')
print(now(),'Verify unchanged human submissions and final SQLite integrity',flush=True)
unchanged={}
for pid in [1,5,6]:
    live=native_tasks(cfg,pid)
    unchanged[str(pid)]={t['id']:fingerprint(t) for t in snapshots[str(pid)]}=={t['id']:fingerprint(t) for t in live}
assert all(unchanged.values()),unchanged
latest_unchanged=(cfg.state_root/'latest_checkpoint.json').read_bytes()==(out/'private/latest_checkpoint.json').read_bytes()
assert latest_unchanged
with sqlite3.connect(Path(backup['source']).as_uri()+'?mode=ro',uri=True) as conn:
    integrity=conn.execute('PRAGMA integrity_check').fetchall()
assert integrity==[('ok',)]
assert file_hash(backup['backup'])==backup['backup_sha256']
source={t['data']['group_id']:t for t in snapshots['1']}; reviews={t['id']:t for t in snapshots['6']}
rows=[]
for row in pre['tasks']:
    original=source[row['group_id']]; a=select_annotation(reviews[row['review_task_id']]); r=a['result']
    expected=content_fields(saved_annotation(original)['result']); actual=content_fields(r)
    row['differs_from_current_fields']=sorted(k for k in expected.keys()|actual.keys() if expected.get(k)!=actual.get(k))
    row['missing_semantic_confirmations']=sorted(set(SEMANTIC_FLAGS)-set(multi(r,'semantics')))
    row['existing_rejection_override_valid']=None
    if choice(saved_annotation(original)['result'],'status',False)=='rejected':
        row['existing_rejection_override_valid']=(choice(r,'review_decision')=='rejected' or (choice(r,'rejection_override',False)=='change_rejection_based_on_new_evidence' and bool(text(r,'rejection_evidence',False))))
    rows.append(row)
verification={'created_at':now(),'projects_unchanged':unchanged,'latest_checkpoint_unchanged':latest_unchanged,'sqlite_integrity':integrity,'backup_hash_verified':True,'new_checkpoint_created':False,'tasks':rows}
write_json(out/'failure_diagnostics.json',verification,immutable=True)
t2=next(r for r in rows if r['original_task_id']==2)
assert t2['existing_rejection_override_valid'] is False
header='''# Annotation finalization blocked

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
'''
lines=[]
for r in rows:
    err='; '.join(r['errors']) or 'pass'
    if r['existing_rejection_override_valid'] is False:
        err+='; reversal of rejection lacks required evidence'
    lines.append(f"| {r['original_task_id']} | [{r['review_task_id']}](http://127.0.0.1:8081/projects/6/data?task={r['review_task_id']}) | {r['source_version_decision']} | {err} | {r['content_validation']} | {', '.join(r['differs_from_current_fields']) or 'none'} |")
footer=f'''

## Backup

Original database: `{backup['source']}` ({backup['source_size']} bytes at backup).

Consistent SQLite backup: `{backup['backup']}`.

Backup SHA256: `{backup['backup_sha256']}`.

Original file SHA256 observed before online backup: `{backup['source_sha256_before_backup']}`. A live-file checksum is observation evidence; the SQLite backup API supplies the consistent snapshot. Backup owner/group and file mode match the source; its enclosing directory is owner-only. Backup integrity and checksum were checked again after finalization failed.

## Commands and continuation

The completed job has exit status in `finalization.exit`; its finished tmux window has exited. The `ac_prepare` session and review service remain available:

```bash
cd {Path.cwd()}
/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_prepare
cat {out}/finalization.exit
tail -n 100 {out}/logs/finalization.log
```

After the human corrections, use a new timestamped attempt with the same official command from `experiments/remote_a100/run-20261113T155301Z-cd719d/OPERATIONS.md`. Do not overwrite this run or change the validation policy. Phase 2 and later stages were not executed because the user explicitly requires stopping after finalization failure.
'''
with (out/'annotation_finalization_report.md').open('x') as f:
    f.write(header+'\n'.join(lines)+footer)
frozen=read_json(out/'frozen_checkpoint_verified.json')
report=f'''# AndroidControl ACL 2027 run: blocked at human-review finalization

Run: `{out.name}`. Started 2026-11-14T03:51:41Z in persistent `ac_prepare`; wrapper PID 12397. Official finalization exited 1. Exact failure: `ValueError: No submitted working copy for this group`.

- **Canonical checkpoint:** no new checkpoint. Verified frozen pre-review checkpoint `{frozen['id']}` remains historical only and was not used for evaluation.
- **Review decisions:** 20 submitted self_reviews, all recorded as approved. Fifteen invalid source-version selections; Task 2 also reverses rejection without the required explicit new evidence. Additional semantic/provenance failures affect tasks 1, 4 and 19. Canonically approved group count is not established; no core dataset was published.
- **Data verification:** all 20 screenshot hashes and immutable source/review bindings verify. Project 1, 5 and 6 fingerprints unchanged; SQLite integrity OK. Detailed task mapping and human corrections: [annotation_finalization_report.md](annotation_finalization_report.md).
- **Storage quota:** not re-inspected in this run because Phase 1 failed. Personal/group quota remains unverified; filesystem free space is not quota. No storage gate was asserted to pass.
- **Models downloaded / revisions / hashes:** none in this run; no weight hash verification performed. Existing pinned model configuration unchanged.
- **Models loaded / inference / metrics:** none / none / not computed. No synthetic or fabricated metrics.
- **GPU allocation and process history:** no GPU workloads launched, no existing training/inference jobs or holder services signaled, no sessions stopped. GPU availability/allocation was not asserted or used. Restoration is not applicable because nothing was stopped; no restoration success is claimed.
- **Training:** not launched; valid canonical dataset and split assessment unavailable. Training still requires explicit confirmation.
- **Preservation:** prior runs, original annotations, model files and checkpoints untouched. New read-only audit/report scripts, logs and backup exist only in this run; PROJECT.md receives an append-only entry. Label Studio service remains untouched by this attempt.
- **Remaining blocker:** human correction of the specific inconsistent review fields, followed by a new official finalization attempt. Then verified storage quota, model downloads and environment/adapters, legitimate GPU allocation, evaluation and mandatory restoration checks remain to be done.

Consistent backup: `private/label_studio.sqlite3.backup`  
SHA256: `{backup['backup_sha256']}`.

Evidence: `review_preflight.json`, `failure_diagnostics.json`, `source_version_differences.json`, `database_backup.json`, `logs/finalization.log`, `finalization.exit`. Native annotation snapshots and backup are protected in `private/`; no credentials were copied or printed in this run.
'''
with (out/'REPORT.md').open('x') as f:
    f.write(report)
with Path('PROJECT.md').open('a') as f:
    f.write(f"\n## {now()} — completed-review finalization blocked\n- **Attempt:** {out.relative_to(Path.cwd())}; official finish_review.py in ac_prepare, exit 1: No submitted working copy for this group.\n- **Evidence:** All 20 self_reviews submitted, 0 drafts; all recorded approved, but 15 invalid source-version choices. Task 2 has no required new-evidence rejection override. Additional semantic/provenance errors in tasks 1, 4, 19. No decisions changed.\n- **Preservation:** Consistent SQLite backup verified; Projects 1/5/6 fingerprints and latest checkpoint unchanged; all 20 screenshot hashes valid. No new canonical dataset, model download, inference, training, GPU process stop, or session stop. Detailed actionable report and logs preserved.\n")
write_json(out/'artifact_manifest.json',{'created_at':now(),'files':{str(p.relative_to(out)):file_hash(p) for p in sorted(out.rglob('*')) if p.is_file() and 'logs' not in p.parts and p.name!='artifact_manifest.json'}},immutable=True)
print(now(),'Reports written; unchanged Projects 1/5/6, latest checkpoint, and SQLite integrity verified',flush=True)
