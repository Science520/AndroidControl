from pathlib import Path
import sqlite3
from androidcontrol_annotation.io import Config,read_json,write_json,file_hash,now
from androidcontrol_annotation.pilot_review import fingerprint,saved_annotation
from androidcontrol_annotation.annotations import select_annotation
from androidcontrol_annotation.source_reconciliation import content_fields
from androidcontrol_annotation.service import native_tasks
out=Path(__file__).resolve().parent; cfg=Config('experiments/remote_a100/runtime/review/config.yaml')
pre=read_json(out/'review_preflight.json'); snapshots=read_json(out/'private/project_snapshots.json'); backup=read_json(out/'database_backup.json')
print(now(),'Verify unchanged submissions, checkpoint state, SQLite integrity and backup',flush=True)
unchanged={}
for pid in [1,5,6]:
    unchanged[str(pid)]={t['id']:fingerprint(t) for t in snapshots[str(pid)]}=={t['id']:fingerprint(t) for t in native_tasks(cfg,pid)}
assert all(unchanged.values())
assert (cfg.state_root/'latest_checkpoint.json').read_bytes()==(out/'private/latest_checkpoint.json').read_bytes()
with sqlite3.connect(Path(backup['source']).as_uri()+'?mode=ro',uri=True) as conn: integrity=conn.execute('PRAGMA integrity_check').fetchall()
assert integrity==[('ok',)]
assert file_hash(backup['backup'])==backup['backup_sha256']
source={t['id']:t for t in snapshots['1']}; reviews={t['id']:t for t in snapshots['6']}
session=read_json(out/'private/session.json'); bad=[]
for row in pre['tasks']:
    if not row['errors']: continue
    orig=source[row['original_task_id']]; actual=content_fields(select_annotation(reviews[row['review_task_id']])['result'])
    if row['source_version_decision']=='use_current_source': expected=content_fields(saved_annotation(orig)['result'])
    elif str(orig['id']) in session['historical_resolution_records']: expected=content_fields(session['historical_resolution_records'][str(orig['id'])]['result'])
    else: expected=None
    row['changed_fields_from_selected_version']=sorted(k for k in expected.keys()|actual.keys() if expected.get(k)!=actual.get(k)) if expected is not None else None
    row['matches_current_source']=actual==content_fields(saved_annotation(orig)['result'])
    row['required_selection_for_current_content']='use_current_source' if row['matches_current_source'] else 'manual_reconciliation'
    bad.append(row)
assert [r['original_task_id'] for r in bad]==[1,4,19,20]
write_json(out/'failure_diagnostics.json',{'created_at':now(),'projects_unchanged':unchanged,'latest_checkpoint_unchanged':True,'sqlite_integrity':integrity,'backup_hash_verified':True,'affected_tasks':bad},immutable=True)
rows=[]
for r in bad:
    rows.append(f"| {r['original_task_id']} | [{r['review_task_id']}](http://127.0.0.1:8081/projects/6/data?task={r['review_task_id']}) | `{r['source_version_decision']}` | {', '.join(r['changed_fields_from_selected_version'] or []) or 'No Project 5 working copy exists'} | `{r['required_selection_for_current_content']}` |")
report='''# Annotation finalization: four source-version selections remain

The official `finish_review.py` ran in a new persistent ac_prepare window and exited 1:

```
ValueError: Selected source version differs from edited content; choose manual_reconciliation
```

All 20 reviews are submitted, with no pending drafts. Decisions are **19 approved, 1 rejected, 0 needs_review, 0 needs_context**. All reviewers match original annotator `ls_user:1`, and all reviews use `self_review`. Original Task 2 / Project 6 task 48 is now correctly rejected; it remains excluded. All 19 approved reviews pass the existing content validator (text, provenance, semantic flags, geometry). This is not yet a canonical approved group count because four source-version selections remain invalid.

The remaining corrections affect source-version metadata only. Keep your current reviewed content and actual review decisions. In Project 6, personally select the value below and submit/update each annotation. Do not change Projects 1 or 5, and do not repeat the other reviews.

| Original task | Project 6 task | Current source-version selection | Difference from selected version | Selection matching current reviewed content |
|---|---|---|---|---|
'''+ '\n'.join(rows)+f'''

`manual_reconciliation` records that you edited the source content, including semantic confirmations or provenance. `use_current_source` requires exact agreement with the current source content and status. Task 20 matches that current source exactly and has no Project 5 working copy.

## Preservation and verification

- Consistent SQLite backup: `{backup['backup']}`.
- Backup SHA256: `{backup['backup_sha256']}`.
- Original database: `{backup['source']}`; size at backup {backup['source_size']} bytes; observed pre-backup file SHA256 `{backup['source_sha256_before_backup']}`.
- Backup integrity and SHA256 verified; source SQLite integrity `ok` after finalization failure.
- Projects 1, 5 and 6 retain identical stable task/annotation fingerprints before versus after this attempt.
- All 20 screenshot hashes, review-data hashes, source revision bindings and resolution-proof hashes verify. Frozen checkpoint/source artifact hashes, session seal, current Project 1 fingerprints and all four Project 5 historical resolution proofs verify.
- Latest checkpoint pointer is unchanged; the failure occurs before checkpoint creation. No new canonical checkpoint or approved dataset was created. Task 2's rejected content is not required to satisfy core dataset fields.
- No decisions, content, original annotations or previous attempts were changed. No GPU processes or sessions were stopped. No download, inference or training was launched.

## Evidence and commands

Run: `{out.name}`. Logs contain timestamps and runner PID; `finalization.exit` records exit 1.

```bash
cd {Path.cwd()}
/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_prepare
tail -n 80 {out}/logs/finalization.log
cat {out}/finalization.exit
```

The failed job's window exited normally; ac_prepare and its review service remain available. After these four human selections are submitted, use a new timestamped attempt and the same official finalization command/configuration/session from OPERATIONS.md. No alternate approval workflow or validation bypass is authorized.
'''
with (out/'annotation_finalization_report.md').open('x') as f: f.write(report)
frozen=read_json(out/'frozen_checkpoint_verified.json')
with (out/'REPORT.md').open('x') as f:
    f.write(f'''# AndroidControl ACL 2027 — finalization blocked

Run `{out.name}`; official finalization exit 1: `Selected source version differs from edited content; choose manual_reconciliation`.

- **Canonical checkpoint:** none created. Frozen checkpoint `{frozen['id']}` verified as historical evidence only; not used for evaluation.
- **Human decisions:** 19 approved, 1 rejected (Task 2), 0 needs_review, 0 needs_context. All submitted as self_review by the original annotator; 19 approved content checks pass. Canonical eligible group count remains unestablished.
- **Remaining review blockers:** source-version selection only, original tasks 1, 4, 19, 20. See [exact correction table](annotation_finalization_report.md).
- **Hash verification:** all 20 screenshots and source/review bindings verify; historical checkpoint/source artifacts verify; backup verified; SQLite integrity OK. Projects 1/5/6 and latest checkpoint pointer unchanged.
- **Storage quota:** not re-inspected; the user's Phase 1 failure rule requires stopping. Personal/group quota remains unverified; no storage gate was asserted to pass.
- **Models downloaded/revisions/hashes:** none downloaded in this run; pinned models.yaml unchanged; no weight verification performed.
- **Models loaded / inference:** none. **Metrics:** not computed.
- **GPU allocation/process history:** no GPU workloads launched and no jobs, holders or existing tmux sessions signaled or stopped. Allocation and availability were not used or asserted. Holder restoration is not applicable because no holder was stopped.
- **Training:** not launched; split feasibility cannot be established from an unfinalized dataset; explicit confirmation still required.
- **Unresolved:** four human source-version selections, then canonical dataset verification, actual quota evidence, verified weights, native adapter/environment smoke tests, GPU allocation and evaluation. These later phases were not bypassed.

Backup: `private/label_studio.sqlite3.backup`; SHA256 `{backup['backup_sha256']}`.

Evidence: `review_preflight.json`, `failure_diagnostics.json`, `source_version_differences.json`, `database_backup.json`, `logs/finalization.log`, `finalization.exit`. Native snapshots and backup are in owner-only `private/`; no credentials were printed.
''')
with Path('PROJECT.md').open('a') as f:
    f.write(f"\n## {now()} — corrected-review finalization retry\n- **Attempt:** {out.relative_to(Path.cwd())}; official finish_review.py in ac_prepare exits 1 because edited content selects an unchanged source version.\n- **Progress:** 19 approved and 1 rejected (Task 2); all approved content validators pass. Remaining source-version selections: originals 1, 4, 19 require manual_reconciliation; original 20 matches use_current_source. No other reviews require repetition based on this audit.\n- **Preservation:** Verified consistent backup, unchanged Projects 1/5/6 and checkpoint pointer, all 20 screenshot hashes. No new canonical dataset, model download, metrics, training, GPU stop or session stop. Reports retain exact task links and corrections.\n")
write_json(out/'artifact_manifest.json',{'created_at':now(),'files':{str(p.relative_to(out)):file_hash(p) for p in sorted(out.rglob('*')) if p.is_file() and 'logs' not in p.parts and p.name!='artifact_manifest.json'}},immutable=True)
print(now(),'Preservation verified; reports and exact four-task correction table written',flush=True)
