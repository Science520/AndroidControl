# Prospective grounding preparation — awaiting human review

**Project 8:** http://127.0.0.1:8081/projects/8/data/ (forward local 8081 to server 8080). Server-local URL: http://127.0.0.1:8080/projects/8/data/. Tasks 68–87, 20 candidates, 9 fresh episodes, 9 source-tree application packages. Existing tmux pane ac_prepare:review_service serves the project; it was not restarted.

Read [review instructions](human_review/REVIEW_INSTRUCTIONS.md). For clear targets draw exactly one blue visual_target_region and submit your decision, status, contrast and notes. Green verified_action_region rectangles are optional and require independent per-region evidence. If behavior cannot be tested, leave green regions empty and select not_testable + not_assessed; you may still approve an unambiguous blue visual target. No source-action labels or predictions are prefilled. Complete all tasks, including rejection/needs_context decisions, and then request export validation. Do not run inference yet.

## Deliverables

- [prospective_grounding_protocol.md](prospective_grounding_protocol.md): frozen model/interface/scoring contract and separate visual/functional gates.
- [clickable_region_schema.json](clickable_region_schema.json): visual region, optional verified regions, evidence, statuses and decisions.
- [previous_miss_review.md](previous_miss_review.md): source-only old-case package; Task 62 label outcome unresolved.
- [candidate_manifest.json](candidate_manifest.json): exact source bindings, selection decisions, exclusions, 20 candidates.
- [project.json](project.json) and [task_source_mapping.json](task_source_mapping.json): project and per-task URLs.
- [coverage_report.md](coverage_report.md): actual applications/episodes, shortfall to target 25, unknown human contrast coverage and duplicate limitations.
- [artifact_manifest.json](artifact_manifest.json): SHA256 seal for this preparation.

## Verification and limits

15 synthetic contract tests passed. Real initial export is correctly refused for missing human submissions. All 20 served image hashes and exact instruction strings were verified through the authenticated existing service; API accepted and returned the exact XML. Browser interaction was not tested. The UI allows extra rectangles; the export validator enforces exact counts and conditional evidence requirements. Human judgment is still required to assess whether evidence actually proves an action region's full extent.

425 historical files and all referenced fresh source files are unchanged. Previous prompt/parser/settings/model-hash manifest, ten annotations, ten raw responses and original 7/10 metric are preserved; no inference on any old or new example occurred. Actual model weights were not loaded or rehashed here; saved verified weight hashes are pinned and must be checked before any separately authorized future inference. Projects 1–7, their tasks, annotations, drafts and predictions have identical before/after content fingerprints. A consistent SQLite backup is retained under private/ with restricted permissions and ignored by Git.

The current canonical candidate pool supplies 20 eligible entries, not 25 independent episodes: only 9 new episodes remain. Canonical duplicate clusters are exact-image SHA256, not perceptual families. Fresh human annotations and near-duplicate screening are required before eligibility is finalized. No claim of verified functional coverage exists yet.

No model downloads, training, GPU commands, holder changes, Pancancer interruptions, service restarts or app interaction were performed. Stop here for human submissions. Preparation does not grant a pilot or inference go decision.
