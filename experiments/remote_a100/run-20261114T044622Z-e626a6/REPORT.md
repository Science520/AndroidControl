# AndroidControl ACL 2027 — finalization blocked at one field

Run `run-20261114T044622Z-e626a6`; official finish_review.py exit 1: `Selected source version differs from edited content; choose manual_reconciliation`.

- **Canonical checkpoint:** none created; verified frozen historical checkpoint `672b328bdf522fcdf978046c1dca09c6f97ed6a89b84f1169bcf15265c326c7a` is unchanged and was not used for evaluation.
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
SHA256: `cbc4c14273a3b522e9e5497307138bb75ff5ae2647ab3182e6d33be5d49536a9`.
