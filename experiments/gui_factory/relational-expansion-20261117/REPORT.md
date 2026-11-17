# B1 diagnosis and relational expansion — awaiting human review

**Decision: do not start selection training.** Saved B1 predictions were valid JSON, but only 17/32 actions matched the source class (majority comparator 22/32). Balanced accuracy 39.89%; supported-class macro-F1 34.67%. Five gestures were predicted as typing and five as completion. All four correctly classified typing actions failed exact string match; exact mismatch does not itself imply task failure. Two conditional swipe targets were predicted as taps. Validation loss continued to decline. Five reused episodes cannot identify a causal failure mechanism.

| Artifact | Outcome |
|---|---|
| [B1 failure analysis](b1_failure_analysis.md), [matrix](b1_confusion_matrix.csv), [class metrics](b1_per_class_metrics.csv), [gallery](b1_error_gallery/index.html) | CPU analysis of the exact frozen predictions; all 65 B1 seal entries verified |
| [Expansion audit](dataset_expansion_report.md), [acquisition manifest](acquisition_manifest.json) | Verified all 46 source objects. Remaining catalog: 275 objects, 11,477,822,680 bytes, no train-only shard designation. No new source payload downloaded: personal quota unconfirmed. |
| [Pool design](overcomplete_pool_design.md), [feasibility](relational_feasibility_v2.json) | Reference feasible; distinct instruction selection infeasible before human review. No controlled method comparison. |
| [Human queue and review guide](annotation_queue_report.md) | [Project 10](http://127.0.0.1:8081/projects/10/data/): 100 screenshot groups from 49 training episodes, 12 apps. Authoring only; independent verification still required. |
| [Validation design](validation_design_v2.md) | Zero new independent episodes admitted. No old episode relabeled as fresh. |
| [Resource record](resource_lease_report.md) | CPU only; original ECHO holder remained running. |

Next inputs: human group proposals and independent review; confirmed personal storage budget and an eligible training acquisition path. Freeze new component-safe development episodes before model selection. Only after admission should the exact-token solver test distinct feasible selections. No pilot or final-test evaluation.
