# Post-annotation pipeline — stopped at human QA gate

Project: http://127.0.0.1:8081/projects/8/data/

Start with [annotation_qa_report.md](annotation_qa_report.md). All 20 tasks are submitted, but functional_coverage=partial conflicts with zero verified action regions/evidence. Task 68 additionally has two submissions and a draft. Task 76 has a search-bar/search-icon interpretation issue. Preserve existing records; obtain explicit human corrections/reconciliation before a new checkpoint.

Reports:
- [Annotation QA](annotation_qa_report.md)
- [Development grounding: not run](development_grounding_report.md)
- [Prospective release: hold](prospective_protocol_release.md)
- [Sealed pilot: blocked](sealed_pilot_evaluation.md)
- [Multi-model comparison: deferred](multi_model_comparison.md)
- [Relational selection: conditional research design](relational_selection_research_design.md)

QA and report generation ran in remote tmux and persist as logs/checkpoints on the server. Both jobs finish when their current work is complete; no inference is scheduled to bypass the failed gate. No GPU/Pancancer changes occurred. Read-only checkpoint and private SQLite backup preserve the native human evidence. Later corrections require a new timestamped checkpoint, not overwriting this one.
