# AndroidControl ACL 2027 — finalization blocked

Run `run-20261114T043207Z-64999e`; official finalization exit 1: `Selected source version differs from edited content; choose manual_reconciliation`.

- **Canonical checkpoint:** none created. Frozen checkpoint `672b328bdf522fcdf978046c1dca09c6f97ed6a89b84f1169bcf15265c326c7a` verified as historical evidence only; not used for evaluation.
- **Human decisions:** 19 approved, 1 rejected (Task 2), 0 needs_review, 0 needs_context. All submitted as self_review by the original annotator; 19 approved content checks pass. Canonical eligible group count remains unestablished.
- **Remaining review blockers:** source-version selection only, original tasks 1, 4, 19, 20. See [exact correction table](annotation_finalization_report.md).
- **Hash verification:** all 20 screenshots and source/review bindings verify; historical checkpoint/source artifacts verify; backup verified; SQLite integrity OK. Projects 1/5/6 and latest checkpoint pointer unchanged.
- **Storage quota:** not re-inspected; the user's Phase 1 failure rule requires stopping. Personal/group quota remains unverified; no storage gate was asserted to pass.
- **Models downloaded/revisions/hashes:** none downloaded in this run; pinned models.yaml unchanged; no weight verification performed.
- **Models loaded / inference:** none. **Metrics:** not computed.
- **GPU allocation/process history:** no GPU workloads launched and no jobs, holders or existing tmux sessions signaled or stopped. Allocation and availability were not used or asserted. Holder restoration is not applicable because no holder was stopped.
- **Training:** not launched; split feasibility cannot be established from an unfinalized dataset; explicit confirmation still required.
- **Unresolved:** four human source-version selections, then canonical dataset verification, actual quota evidence, verified weights, native adapter/environment smoke tests, GPU allocation and evaluation. These later phases were not bypassed.

Backup: `private/label_studio.sqlite3.backup`; SHA256 `4e0c8de5edd6ed39a094f19629c0098cd828e86dda2db21742e5ade12bed90c2`.

Evidence: `review_preflight.json`, `failure_diagnostics.json`, `source_version_differences.json`, `database_backup.json`, `logs/finalization.log`, `finalization.exit`. Native snapshots and backup are in owner-only `private/`; no credentials were printed.
