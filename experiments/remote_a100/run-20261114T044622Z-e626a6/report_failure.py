from pathlib import Path
import sqlite3
from androidcontrol_annotation.io import Config,read_json,write_json,file_hash,now
from androidcontrol_annotation.pilot_review import fingerprint,saved_annotation
from androidcontrol_annotation.annotations import select_annotation
from androidcontrol_annotation.source_reconciliation import content_fields
from androidcontrol_annotation.service import native_tasks
out=Path(__file__).resolve().parent; cfg=Config('experiments/remote_a100/runtime/review/config.yaml')
pre=read_json(out/'review_preflight.json'); snapshots=read_json(out/'private/project_snapshots.json'); backup=read_json(out/'database_backup.json')
print(now(),'Verifying unchanged annotations and exact remaining source selection',flush=True)
unchanged={str(pid):{t['id']:fingerprint(t) for t in snapshots[str(pid)]}=={t['id']:fingerprint(t) for t in native_tasks(cfg,pid)} for pid in [1,5,6]}
assert all(unchanged.values())
assert (cfg.state_root/'latest_checkpoint.json').read_bytes()==(out/'private/latest_checkpoint.json').read_bytes()
with sqlite3.connect(Path(backup['source']).as_uri()+'?mode=ro',uri=True) as conn: integrity=conn.execute('PRAGMA integrity_check').fetchall()
assert integrity==[('ok',)]
assert file_hash(backup['backup'])==backup['backup_sha256']
bad=[r for r in pre['tasks'] if r['errors']]; assert len(bad)==1 and bad[0]['original_task_id']==5
session=read_json(out/'private/session.json'); review=next(t for t in snapshots['6'] if t['id']==46)
actual=content_fields(select_annotation(review)['result']); working=content_fields(session['historical_resolution_records']['5']['result'])
match=actual==working
assert match, 'Expected historical working-copy match must be verified before recommending it'
write_json(out/'failure_diagnostics.json',{'created_at':now(),'projects_unchanged':unchanged,'latest_checkpoint_unchanged':True,'sqlite_integrity':integrity,'backup_sha256_verified':True,'affected_task':bad[0],'exact_match_to_submitted_project5_working_copy':match},immutable=True)
report=f'''# Finalization blocked by one source-version selection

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

Backup: `{backup['backup']}`.

Backup SHA256: `{backup['backup_sha256']}`.

Original database: `{backup['source']}`; size at backup {backup['source_size']} bytes. Observed original-file SHA256 before the online backup: `{backup['source_sha256_before_backup']}`. The SQLite backup API provides the consistent snapshot; its private enclosing directory is owner-only.

Run: `{out.name}`. Evidence: `review_preflight.json`, `failure_diagnostics.json`, `database_backup.json`, `logs/finalization.log`, `finalization.exit`. Native snapshots remain in protected `private/`.

```bash
cd {Path.cwd()}
/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_prepare
tail -n 80 {out}/logs/finalization.log
cat {out}/finalization.exit
```

Finalization exit 1 is preserved; the completed job window exited, while ac_prepare and its review service remain running. After that single selection is submitted, use a fresh timestamped attempt and the same official workflow. No bypass or alternate approval mechanism was used.
'''
with (out/'annotation_finalization_report.md').open('x') as f: f.write(report)
frozen=read_json(out/'frozen_checkpoint_verified.json')
with (out/'REPORT.md').open('x') as f:
    f.write(f'''# AndroidControl ACL 2027 — finalization blocked at one field

Run `{out.name}`; official finish_review.py exit 1: `Selected source version differs from edited content; choose manual_reconciliation`.

- **Canonical checkpoint:** none created; verified frozen historical checkpoint `{frozen['id']}` is unchanged and was not used for evaluation.
- **Review decisions:** 19 approved, 1 rejected (Task 2), 0 needs_review, 0 needs_context; all 20 submitted self_reviews by the original annotator. All 19 approved content checks pass. Canonical eligible count remains unestablished until official finalization passes.
- **Blocker:** original task 5 / review 46 now selects use_current_source despite different target_boxes. Exact content/status match to its submitted Project 5 working copy verified; select use_submitted_working_copy and submit. Previous four blockers are fixed. [Detailed evidence](annotation_finalization_report.md).
- **Dataset hash verification:** all 20 screenshots and source/review bindings verified; no new core dataset published. Frozen checkpoint/source artifacts verified.
- **Storage quota:** not re-inspected because the user's Phase 1 failure rule requires stopping. Personal/group quota unverified; no storage gate bypassed.
- **Models downloaded/revisions/hashes:** no downloads or weight verification this run; existing pinned model config unchanged.
- **Models loaded / inference / metrics:** none / none / not computed.
- **GPU allocation and process history:** no GPU workloads launched, no existing jobs or holders signaled, no existing tmux sessions stopped. Availability/allocation not asserted or used. Restoration is not applicable because no holder or job was stopped.
- **Training:** not launched; explicit confirmation still required after dataset/split assessment.
- **Preservation:** Projects 1/5/6 and latest checkpoint pointer unchanged; SQLite integrity OK; verified consistent backup and no altered human decisions or prior artifacts.
- **Remaining work:** one human source-version selection, new official finalization attempt, dataset verification, quota evidence, model download and native environment/adapter checks, GPU allocation, evaluation and restoration checks.

Backup: `private/label_studio.sqlite3.backup`  
SHA256: `{backup['backup_sha256']}`.
''')
with Path('PROJECT.md').open('a') as f:
    f.write(f"\n## {now()} — finalization retry: one source selection remains\n- **Attempt:** {out.relative_to(Path.cwd())}; official finish_review.py in ac_prepare exits 1. Previously reported originals 1, 4, 19, 20 now pass. Original 5 / review 46 changed to use_current_source, but target_boxes differ; exact match to Project 5 working copy verified. Only this task requires use_submitted_working_copy and resubmission.\n- **State:** 19 approved content checks pass; Task 2 rejected. All 20 screenshots and bindings verified; backup and SQLite integrity OK; Projects 1/5/6 and latest checkpoint unchanged. No new dataset, model downloads, inference, training, or GPU/session stops.\n")
write_json(out/'artifact_manifest.json',{'created_at':now(),'files':{str(p.relative_to(out)):file_hash(p) for p in sorted(out.rglob('*')) if p.is_file() and 'logs' not in p.parts and p.name!='artifact_manifest.json'}},immutable=True)
print(now(),'Reports complete; exact match to submitted Project 5 working copy verified',flush=True)
