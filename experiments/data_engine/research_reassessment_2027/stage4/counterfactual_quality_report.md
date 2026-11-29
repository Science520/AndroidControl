# Counterfactual pilot quality report

29 November 2026. **800 source groups / 11,966 records** constructed and checked. These are valid source-backed transformation groups, not 800 independently verified semantic-conflict groups. No sealed test labels, new model training, GPU lease or Label Studio modification.

| Source / split | Groups |
|---|---:|
| android_control/train | 400 |
| android_control/validation | 100 |
| gui_odyssey/train | 200 |
| gui_odyssey/validation | 100 |

At most one source per episode. Every variant preserves its anchor action, original fields, image reference/hash and provenance. Every group stays in one source split. Missing/marker transformations change precisely the declared fields. The data include explicit literal argument and observed-prefix conflicts, exact redundancy controls and content-preserving format-order controls. Wrong-goal or underdetermined missing-context variants are **not admitted to fallback-action training**.

| Transformation | Records |
|---|---:|
| original | 800 |
| remove_goal | 800 |
| remove_history | 800 |
| remove_goal_history | 800 |
| remove_step_instruction | 800 |
| remove_goal_step_instruction | 800 |
| remove_history_step_instruction | 800 |
| remove_goal_history_step_instruction | 800 |
| marker_goal | 800 |
| marker_history | 800 |
| marker_step_instruction | 800 |
| repeat_instruction | 800 |
| goal_append_instruction | 800 |
| wrong_history_last_action | 682 |
| wrong_step_instruction_argument | 52 |
| wrong_goal_argument | 32 |
| format_reordered | 800 |

Validation statuses are intentionally narrower than semantic correctness:

| Status | Records |
|---|---:|
| source_verified | 800 |
| verified_transformation | 10400 |
| verified_provenance_conflict | 682 |
| verified_action_conflict_not_semantic_recovery | 84 |

## Duplicate and split audit

| Dataset | Exact train/validation RGB pairs | Near-matched validation rows | Training episodes quarantined |
|---|---:|---:|---:|
| AndroidControl | 0 | 14 | 27 |
| GUIOdyssey | 11 | 485 | 420 |

The separate 800-group pilot audit found zero exact or threshold-near cross-split pairs, including cross-dataset comparisons. Three near pairs remain within splits (two in training, one in GO validation); use image-cluster sensitivity for later inference. All pilot training anchors avoid those quarantined episodes. The AndroidControl quarantine also includes episode 2853: record ac:2853:7 has source dimensions 2400×1080 but actual image dimensions 1080×2400 (hash unchanged). This can invalidate coordinate normalization; the source is preserved and excluded, not silently repaired. The failed image-check log is retained. The original checkpoints were trained before this audit: quarantining a new pilot does not remove their old image exposure. Audits are dataset-specific; no pooled cross-dataset training is released. Full unused training pools and sealed images remain outside pixel-audit scope. See audit/duplicate_audit.json, the pair JSONLs, audit/quarantine_train_episodes.json and audit/split_integrity.json. Exact duplicate variants are intentional paired interventions and must not be treated as independent samples.

## What is and is not verified

Source conversion and selected image hashes passed; 5,290 prepared AndroidControl target/history rows were independently checked against its safe source pool. All 62,079 GO action/history rows matched raw eligible annotations. Original publisher correctness has not been newly reviewed by two humans.

Argument edits prove disagreement with a recorded string; history edits prove a false prefix entry. They do not prove the input still identifies a unique correct action. Reversing text is an intentionally simple diagnostic, not naturalistic misinformation. Goal–I literal conflicts are indexed separately from history–prefix provenance conflicts. **No verified history–instruction semantic conflicts or visually inapplicable/near-miss semantic conflicts are released as ground truth.** Unknown categories remain explicit.

Natural semantic redundancy and functional equivalence are null. The independently trained history-type probe and lexical metrics are saved separately from checkpoint results. Artificially copying I into G is not an independent natural redundancy measurement. The main H4 gate remains pending blinded sufficiency labels.

## Review supply

25 adjudication candidates and 24 distinct masked source tasks prepared, not uploaded. Two saved Project 12 reviews confirm visible alternate intents but mark functional regions unassessed. Project 9's saved snapshot has no annotations; Project 13 is a synthetic schema test and excluded. A directly inspected clock screen shows PM selected under a 1 p.m. goal; “select PM” is not automatically wrong. “Select AM” is a new visual candidate pending independent review, without fabricated coordinates or element IDs.

Only human_review/masked_tasks.json is the first-round upload payload. Target-bearing tasks.json and private_adjudication_mapping.json remain adjudication-side. Form: human_review/label_config.xml. Two independent reviewers and separate locked adjudication are required. This is the exact unmet condition that prevents a semantic-conflict training release; it is not repaired by increasing variant counts.

## Existing checkpoint check

Archived M and L outputs were reused on exactly matching pilot source IDs/prompts across three seeds and three missing-context cells. Prediction and adapter hashes were checked; no new generations or GPU-hours. See existing_checkpoint_pilot_results.md. These are retrospective subset results on previously seen validation outcomes, not new confirmation or evaluation of the new semantic conflicts. No GUIOdyssey checkpoint outcome is claimed.

## Reproduction and artifacts

Follow the complete ordered reproduction steps in README.md, including pilot duplicate checks and target-free model-input preparation before validation, with OMP/BLAS threads limited and outputs redirected to logs. Audit/build uses the existing Qwen environment's Pillow/NumPy; statistics use the pre-existing anaconda SciPy/scikit-learn environment. No package installation is required to reproduce; the failed pip attempt and canceled redundant download are preserved in logs.

Manifest: counterfactual_manifest.json. Original data: data/originals.jsonl. Variants: data/counterfactual_records.jsonl. Metrics: data/redundancy_metrics.jsonl and data/redundancy_all_matched.jsonl. Representative examples: data/representative_examples.jsonl. Tests: logs/validation.log. Source code, reports, audit files and data are SHA-256 sealed; images remain referenced by hash/path. Logs of the initial interrupted audit and resumed run are preserved.
