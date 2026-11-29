"""Generate result-bound reports after audit, validation and exact-prompt reuse finish."""
import hashlib,json,pathlib,platform,datetime,re
HERE=pathlib.Path(__file__).resolve().parents[1];ROOT=HERE.parents[3]
read=lambda name:json.loads((HERE/name).read_text())
def write(name,s):(HERE/name).write_text(s.strip()+'\n')
def table(mapping):return '\n'.join('| '+str(k)+' | '+str(v)+' |' for k,v in mapping.items())
def main():
    a=read('audit/source_audit.json');d=read('audit/duplicate_audit.json');s=read('audit/pilot_statistics.json');ex=read('audit/supplemental_source_checks.json');red=read('audit/redundancy_summary.json');ev=read('audit/existing_checkpoint_results.json')
    g=d['gui_odyssey']; ac=d['android_control'];t=a['typing_validation']
    write('gui_odyssey_audit.md',f'''
# GUIOdyssey audit: matched training is not ready

29 November 2026. Audited current files, not inherited counts. No sealed test labels/examples were opened. All generated evidence is under audit/; script: scripts/audit_build.py, with supplemental checks in scripts/finalize_data.py. Historical source files remain unchanged.

## Verified source and split facts

- {a['eligible_episodes']:,} eligible episodes, {a['eligible_rows']:,} rows: exact intersection of official random/task/device/app train ID lists. {a['sealed_ids_only']:,} IDs in the union of official test lists are excluded.
- Every eligible raw annotation matched its published Git blob hash, episode ID, contiguous steps and length. Every converted action, goal, step instruction and prior-three-action history matched the raw source. Zero missing eligible screenshot files.
- Prepared training: 4,000 rows / 2,461 episodes. Development validation: 1,000 scored rows / 200 episodes, selected five per episode; 2,905 total screens in those episodes. Probe: 200 other train episodes. Episode intersections are empty, and prepared files match their manifests.
- Existing split metadata reports 58 dev meta-tasks, all present in training, 100 dev apps, none unseen in training, and five eligible devices. This is an in-domain development split inside official training, not an official held-out app/device/task test.

## Typing count verification

| Quantity | Actual current files |
|---|---:|
| Typing validation rows | {t['n']} |
| Normalized target appears in goal | {t['in_goal']} |
| Target absent from goal | {t['not_in_goal']} |
| Target appears verbatim after normalization in I | {t['in_instruction']} |
| Target appears in serialized prior H | {t['in_history']} |
| Independent episodes | {t['episodes']} |
| Episodes contributing in-goal / absent-goal strata | {t['episodes_in_goal']} / {t['episodes_not_in_goal']} |

The two episode strata overlap: their counts must not be summed as independent clusters. Per-example audit, including exact texts and flags, is audit/gui_odyssey_typing_validation.jsonl. Counts use casefold + whitespace collapse + substring, matching Stage 3; this is not a semantic test. Across all eligible typing rows: {a['typing_eligible']['n']:,}, with {a['typing_eligible']['in_instruction']:,} literal argument occurrences in I and {a['typing_eligible']['in_goal']:,} in G.

## Screenshot duplicates and state identity

The matched train subset was compared against **all 2,905 screens in validation episodes**, including unscored steps. Images were byte-hashed, RGB-pixel-hashed with dimensions, and perceptually hashed with the repository's 256-bit dHash. Exact means identical decoded RGB pixels/dimensions; near means Hamming distance ≤2. This is conservative visual similarity, not proof of identical semantic state.

| Check | Count |
|---|---:|
| Matched training rows | {g['train_rows']} |
| Validation-episode rows checked | {g['validation_rows_checked']} |
| Exact RGB cross-split pairs | {g['exact_cross_split_pairs']} |
| Validation rows with a near training match | {g['near_validation_rows_hamming_le2']} |
| Entire matched training episodes quarantined for pilot | {g['quarantined_train_episodes']} |
| Duplicate training image uses beyond first byte hash | {g['train_byte_duplicate_excess']} |
| Duplicate validation image uses beyond first byte hash | {g['validation_byte_duplicate_excess']} |

The filename-only historical check did not establish image independence. Pair IDs are in audit/gui_odyssey_near_duplicates.jsonl and exact examples in audit/duplicate_audit.json. Quarantine affects Stage 4 pilot selection only; the old 4,000-example training file is NOT silently rewritten. The unused 59,163-step train pool has not received a complete pixel/near-duplicate audit, so replacement sampling requires a new audit. Sealed screenshots were not decoded for comparison; independence from their image content is not certified.

There is an episode app-name list, device/category/meta-task metadata and per-step filename. There is no independently validated persistent screen-state ID, active-app ID or complete element tree in the common adapter. Byte/pixel/perceptual hashes are audit keys, not state semantics. SAM2 boxes are generated proposals, not verified functional regions. In the audited GO image rows, {ex['go_image_device_size_mismatch']} of {ex['go_audited_image_rows']} differ from recorded device dimensions; use actual image dimensions and report orientation, not the device dimensions blindly. Invalid converted pointer/scroll actions found across eligible rows: {len(ex['go_invalid_action_source_ids'])}.

## Provenance, overlap and history

Low-level I is action-conditioned synthetic annotation, confirmed in [GUIOdyssey §8.3](https://arxiv.org/html/2406.08451v2#S8.SS3). This is privileged target-derived supervision, not evidence of train/test leakage by itself. The corpus cannot independently establish robustness to naturally authored low-level instructions without a separate provenance stratum. Goal templates are rewritten; lexical overlap can be induced by the generation process. Do not interpret I/G similarity as two independent measurements of intent.

The history adapter copies the previous three converted actions, without the current/future action; all eligible rows passed equality checks. Publisher semantic context/intention/description are preserved under original metadata but not supplied as history to models. History consistency does not prove sufficiency for the next action. Natural lexical and history-probe results are in audit/redundancy_summary.json; semantic overlap and functional substitutability remain unvalidated.

## Action-space compatibility

| GUIOdyssey action | Adaptation / limitation |
|---|---|
| CLICK / LONG_PRESS | First recorded point divided by 1000; compare actual image layout; inherited 0.14-radius scoring is permissive and not functional success |
| SCROLL | Finger-up maps to content-down, etc.; trajectories reduced to dominant direction, information lost |
| TEXT | Exact text retained; inherited evaluation ignores case/outer whitespace; add case-sensitive sensitivity |
| KEY_HOME / KEY_BACK | home / back, shared |
| KEY_APPSELECT | recent_apps, no AndroidControl counterpart |
| COMPLETE / INCOMPLETE | Native-only terminal classes; do not map to wait |
| AndroidControl wait / open_app | No direct GUIOdyssey counterpart |

Current GO validation has no back or long_press examples, so these cannot support validation claims despite being in the shared schema. Schema-adapted transfer must be labeled. No online task success is measured.

## Script-by-script readiness review

| Files read | Assessment |
|---|---|
| eligibility.py | Correct conservative ID-only intersection/union; Stage 4 independently recomputed it |
| download_annotations.py | Eligible-only fetch and Git blob checks; uses bounded retries |
| import_annotations_from_clone.py | Reads eligible annotations and verifies blob hashes; deletes clone annotations/.git after success. Historical clone acquisition may have contained sealed files; do not repeat a claim that they were never downloaded |
| download_screenshots.sh | Checks archive hashes/sizes; whole archive contains sealed screenshots. Stage 4 never opens sealed entries; the script's final echo is not a failure-propagating gate |
| extract_eligible.sh | Writes allowlist and lists archive; does not itself perform extraction. Existing 7z log reports 62,079 extracted files, rc=0 |
| after_extract.sh | Polls for marker, then runs verify/build; can wait indefinitely and ends with echo, obscuring exit-status propagation |
| adapter.py | Raw/action/history conversion reproduced; code executes writes on import, so Stage 4 extracts only its pure target function via AST |
| schema_audit.py | Reads all_annot.json including sealed goal text for overlap; NOT rerun under this task's stricter no-test-example policy |
| build_dev_split.py | Episode-safe, removes equal goal strings; checks image filenames, not contents; meta-task/app overlap remains |
| verify_extraction.py | Only 3,000-image decode sample, not all images; Stage 4 verifies matched inputs plus all dev-episode screens |
| build_data_go.py | **Guard bug:** `not sealed and not scroll or direction` accepts a sealed scroll with a truthy direction. Actual prepared IDs are clean, but assertion is not a safe gate. Fix with separate unconditional episode assertion before image/label access; never rely on this expression |
| go_common.py | Shared scoring retained, new action schema/prompt; 0.14 pointer tolerance is not official task success |
| train_masked_go.py | Imports existing trainer and patches module globals; no duplicate-audit readiness precondition; not launched |
| cross_eval_go.py | Holds target labels in inference process and scores there; legacy `if meta exists: continue` does not independently validate resumed contents. Replace with target-free model inputs and CPU joining before prospective evaluation |

## Decision

**Hold full matched training.** Prerequisites: versioned decontaminated split; unconditional sealed-ID checks; audit any replacement images; target-free evaluation; fixed schema/scorer and provenance strata; independently reviewed semantic/sufficiency labels; power assessment; internal method review. Existing prepared IDs passed exclusion, so the code bug is a risk in the pipeline, not a claim of observed test contamination. The prospective protocol is [gui_odyssey_evaluation_protocol.md](gui_odyssey_evaluation_protocol.md).
''')
    write('counterfactual_quality_report.md',f'''
# Counterfactual pilot quality report

29 November 2026. **{s['groups']} source groups / {s['records']:,} records** constructed and checked. These are valid source-backed transformation groups, not {s['groups']} independently verified semantic-conflict groups. No sealed test labels, new model training, GPU lease or Label Studio modification.

| Source / split | Groups |
|---|---:|
{table(s['by_dataset_split'])}

At most one source per episode. Every variant preserves its anchor action, original fields, image reference/hash and provenance. Every group stays in one source split. Missing/marker transformations change precisely the declared fields. The data include explicit literal argument and observed-prefix conflicts, exact redundancy controls and content-preserving format-order controls. Wrong-goal or underdetermined missing-context variants are **not admitted to fallback-action training**.

| Transformation | Records |
|---|---:|
{table(s['transformations'])}

Validation statuses are intentionally narrower than semantic correctness:

| Status | Records |
|---|---:|
{table(s['validation_status'])}

## Duplicate and split audit

| Dataset | Exact train/validation RGB pairs | Near-matched validation rows | Training episodes quarantined |
|---|---:|---:|---:|
| AndroidControl | {ac['exact_cross_split_pairs']} | {ac['near_validation_rows_hamming_le2']} | {ac['quarantined_train_episodes']} |
| GUIOdyssey | {g['exact_cross_split_pairs']} | {g['near_validation_rows_hamming_le2']} | {g['quarantined_train_episodes']} |

The separate 800-group pilot audit found zero exact or threshold-near cross-split pairs, including cross-dataset comparisons. Three near pairs remain within splits (two in training, one in GO validation); use image-cluster sensitivity for later inference. All pilot training anchors avoid those quarantined episodes. The AndroidControl quarantine also includes episode 2853: record ac:2853:7 has source dimensions 2400×1080 but actual image dimensions 1080×2400 (hash unchanged). This can invalidate coordinate normalization; the source is preserved and excluded, not silently repaired. The failed image-check log is retained. The original checkpoints were trained before this audit: quarantining a new pilot does not remove their old image exposure. Audits are dataset-specific; no pooled cross-dataset training is released. Full unused training pools and sealed images remain outside pixel-audit scope. See audit/duplicate_audit.json, the pair JSONLs, audit/quarantine_train_episodes.json and audit/split_integrity.json. Exact duplicate variants are intentional paired interventions and must not be treated as independent samples.

## What is and is not verified

Source conversion and selected image hashes passed; {ex['ac_targets_and_histories_verified']:,} prepared AndroidControl target/history rows were independently checked against its safe source pool. All {a['eligible_rows']:,} GO action/history rows matched raw eligible annotations. Original publisher correctness has not been newly reviewed by two humans.

Argument edits prove disagreement with a recorded string; history edits prove a false prefix entry. They do not prove the input still identifies a unique correct action. Reversing text is an intentionally simple diagnostic, not naturalistic misinformation. Goal–I literal conflicts are indexed separately from history–prefix provenance conflicts. **No verified history–instruction semantic conflicts or visually inapplicable/near-miss semantic conflicts are released as ground truth.** Unknown categories remain explicit.

Natural semantic redundancy and functional equivalence are null. The independently trained history-type probe and lexical metrics are saved separately from checkpoint results. Artificially copying I into G is not an independent natural redundancy measurement. The main H4 gate remains pending blinded sufficiency labels.

## Review supply

{ s['human_review_tasks'] } adjudication candidates and {s['masked_review_tasks']} distinct masked source tasks prepared, not uploaded. Two saved Project 12 reviews confirm visible alternate intents but mark functional regions unassessed. Project 9's saved snapshot has no annotations; Project 13 is a synthetic schema test and excluded. A directly inspected clock screen shows PM selected under a 1 p.m. goal; “select PM” is not automatically wrong. “Select AM” is a new visual candidate pending independent review, without fabricated coordinates or element IDs.

Only human_review/masked_tasks.json is the first-round upload payload. Target-bearing tasks.json and private_adjudication_mapping.json remain adjudication-side. Form: human_review/label_config.xml. Two independent reviewers and separate locked adjudication are required. This is the exact unmet condition that prevents a semantic-conflict training release; it is not repaired by increasing variant counts.

## Existing checkpoint check

Archived M and L outputs were reused on exactly matching pilot source IDs/prompts across three seeds and three missing-context cells. Prediction and adapter hashes were checked; no new generations or GPU-hours. See existing_checkpoint_pilot_results.md. These are retrospective subset results on previously seen validation outcomes, not new confirmation or evaluation of the new semantic conflicts. No GUIOdyssey checkpoint outcome is claimed.

## Reproduction and artifacts

Follow the complete ordered reproduction steps in README.md, including pilot duplicate checks and target-free model-input preparation before validation, with OMP/BLAS threads limited and outputs redirected to logs. Audit/build uses the existing Qwen environment's Pillow/NumPy; statistics use the pre-existing anaconda SciPy/scikit-learn environment. No package installation is required to reproduce; the failed pip attempt and canceled redundant download are preserved in logs.

Manifest: counterfactual_manifest.json. Original data: data/originals.jsonl. Variants: data/counterfactual_records.jsonl. Metrics: data/redundancy_metrics.jsonl and data/redundancy_all_matched.jsonl. Representative examples: data/representative_examples.jsonl. Tests: logs/validation.log. Source code, reports, audit files and data are SHA-256 sealed; images remain referenced by hash/path. Logs of the initial interrupted audit and resumed run are preserved.
''')
    rows=[]
    for m,cells in ev['metrics'].items():
        for c,v in cells.items():rows.append(f"| {m} | {c} | {v['episodes']} | {100*v['mean']:.1f} | {100*v['ci95'][0]:.1f}–{100*v['ci95'][1]:.1f} | "+', '.join(f'{100*x:.1f}' for x in v['per_seed'])+' |')
    write('existing_checkpoint_pilot_results.md','''# Existing checkpoint pilot: exact-prompt retrospective reuse

29 November 2026. This saves compute by joining the newly hash-selected pilot to unchanged archived predictions. Zero new generations, zero GPU-hours. These validation outcomes were observed in Stage 3; this is not a prospective replication or a result on the newly created conflicts. The model/input pairing must match exactly; otherwise no cached prediction is used.

I0 = screenshot only; I1 = screenshot + goal; I2 = screenshot + goal/history. Original demonstration agreement under missing information is reported without claiming that the action is identifiable. One original per episode; average three seeds per episode, then 10,000 percentile bootstrap draws over episodes. SciPy bootstrap seed 20261129. Point estimates and intervals are conditional on these three existing checkpoints.

| Model | Cell | Episodes | Accuracy % | 95% episode interval | Seeds % |
|---|---|---:|---:|---|---|
'''+ '\n'.join(rows)+'''

Source hashes, exact prompts and adapter hashes passed in scripts/reuse_checkpoint_predictions.py. Full records: data/reused_predictions.jsonl. The pilot is a retrospective, hash-selected subset, not a fresh held-out split. These are clean matches to the archived input protocol, not claims of clean training-image exposure: original checkpoints retain any near duplicates detected by the new audit. Do not interpret differences between these subset means as a new H4 test. New conflict, near-miss, native/full-context and GUIOdyssey cells remain unevaluated; Stage 3 contains the full native-condition reference.
''')
    write('duplicate_audit.md', '# Duplicate audit\n\nSee [GUIOdyssey audit](gui_odyssey_audit.md) and [quality report](counterfactual_quality_report.md) for scope, thresholds and implications. Machine counts:\n\n```json\n'+json.dumps(d,indent=2)+'\n```')
    write('split_integrity_report.md','# Split integrity\n\n```json\n'+json.dumps(read('audit/split_integrity.json'),indent=2)+'\n```\n\nThe manifest preserves historical source splits. Pilot training quarantines entire episodes with exact/near validation image links; all variants retain the source assignment. Review-only candidates remain outside training. This does not detox already trained checkpoints or certify unseen sealed image content.')
    with (HERE/'existing_checkpoint_pilot_results.md').open('a') as f:
        f.write(f"\nExposure audit: {ev['pilot_originals_near_old_training']} of the 100 selected AndroidControl validation anchors have a threshold-near match in the original checkpoint training subset. IDs: {', '.join(ev['pilot_original_ids_near_old_training'])}. No new-training claim is based on these reused results.\n")
    write('redundancy_audit.md', '# Independent redundancy audit\n\nNo checkpoint output was used to fit these metrics. History-only TF–IDF/logistic models use prior action types, grouped out-of-fold training predictions and untouched validation episodes. Neither action-type prediction nor lexical overlap establishes functional sufficiency.\n\n```json\n'+json.dumps(red,indent=2)+'\n```\n\nGUIOdyssey history-type accuracy is 63.9%, versus 63.8% for always predicting the training majority class. This is weak predictive evidence; it cannot support a claim that history independently identifies the next action. Semantic and functional-equivalence values stay null. The train-only lexical thresholds are dataset-specific and cannot be pooled without checking definition and provenance compatibility.')
    spec={'title':'Stage 4 independent context sufficiency — masked pilot','status':'prepared_not_uploaded','tasks_file':'human_review/masked_tasks.json','task_count':s['masked_review_tasks'],'config_file':'human_review/label_config.xml','reviewers_required':2,'separate_adjudication_candidates':s['human_review_tasks'],'existing_projects_to_modify':[],'authorization_needed':'User explicitly instructed to ask before uploading a new human-review project.'}
    (HERE/'human_review/project_spec.json').write_text(json.dumps(spec,indent=2)+'\n')
    print('Reports generated from completed machine evidence.',flush=True)
if __name__=='__main__':main()
