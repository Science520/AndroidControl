# Stage 4 release

Start with [quality and scope](counterfactual_quality_report.md), [GUIOdyssey audit](gui_odyssey_audit.md), and the [seven decision-gate answers](acl2027_research_proposal.md).

The pilot contains 800 original episode groups and 11,966 total records (including originals), across 600 training and 200 validation groups. It is a source-verified transformation pilot, not a human-verified semantic-conflict benchmark. Training remains on hold.

Requested deliverables:

- [GUIOdyssey audit](gui_odyssey_audit.md) and [prospective evaluation protocol](gui_odyssey_evaluation_protocol.md)
- [Counterfactual design](counterfactual_data_design.md), [quality report](counterfactual_quality_report.md), [hash manifest](counterfactual_manifest.json)
- [H4 reassessment and preregistration](h4_reassessment.md)
- [Critical prior-work update](prior_work_update.md)
- [Algorithm candidates](algorithm_candidates.md) and [design proposal](algorithm_design_proposal.md)
- [Minimal experiment plan](minimal_experiment_plan.md)
- [ACL research proposal and decision gate](acl2027_research_proposal.md)

Additional evidence: [duplicate audit](duplicate_audit.md), [split integrity](split_integrity_report.md), [examples](representative_examples.md), [redundancy audit](redundancy_audit.md), [archived checkpoint subset results](existing_checkpoint_pilot_results.md), [internal review](internal_review.md), [new human-review package](human_review/README.md).

Reproduce from the AndroidControl repository root. Use the existing Qwen environment's Python for audit/build and pilot image comparisons, system Python for pure JSON processing, and `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/anaconda3/bin/python` for SciPy/scikit-learn. Set `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=''`. Execute scripts in order:

1. `scripts/audit_build.py` (source and image checks, pilot; image cache is resumable)
2. `scripts/audit_pilot_duplicates.py`
3. `scripts/finalize_data.py`
4. `scripts/prepare_model_inputs.py` and `scripts/representative_examples.py`
5. `scripts/redundancy_audit.py`
6. `scripts/reuse_checkpoint_predictions.py`
7. `scripts/validate_release.py` (redirect output to `logs/validation.log`)
8. `scripts/write_reports.py`
9. `scripts/seal_release.py`

All script paths above are relative to this stage4 directory; pass full repository-relative paths when running from the repository root. Preserve existing audit/failure logs and redirect new runs to distinct logs. Reproduction rewrites this generated release and its manifest; copy the release first if an immutable historical copy is required. No script launches training, downloads a model, borrows a GPU or uploads annotations.

Human review is prepared but not uploaded: 24 masked tasks and 25 adjudication candidates, requiring two independent reviewers. Upload only the masked payload after approval; the target-bearing adjudication files must remain separate.
