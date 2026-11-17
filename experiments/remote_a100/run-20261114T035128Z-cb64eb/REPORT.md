# AndroidControl ACL 2027 run: blocked at human-review finalization

Run: `run-20261114T035128Z-cb64eb`. Started 2026-11-14T03:51:41Z in persistent `ac_prepare`; wrapper PID 12397. Official finalization exited 1. Exact failure: `ValueError: No submitted working copy for this group`.

- **Canonical checkpoint:** no new checkpoint. Verified frozen pre-review checkpoint `672b328bdf522fcdf978046c1dca09c6f97ed6a89b84f1169bcf15265c326c7a` remains historical only and was not used for evaluation.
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
SHA256: `a83ee4973250280de838952d21be38623b6a14c5d36e2efea6cfa74490d13c9e`.

Evidence: `review_preflight.json`, `failure_diagnostics.json`, `source_version_differences.json`, `database_backup.json`, `logs/finalization.log`, `finalization.exit`. Native annotation snapshots and backup are protected in `private/`; no credentials were copied or printed in this run.
