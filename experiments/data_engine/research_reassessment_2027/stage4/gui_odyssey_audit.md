# GUIOdyssey audit: matched training is not ready

29 November 2026. Audited current files, not inherited counts. No sealed test labels/examples were opened. All generated evidence is under audit/; script: scripts/audit_build.py, with supplemental checks in scripts/finalize_data.py. Historical source files remain unchanged.

## Verified source and split facts

- 4,102 eligible episodes, 62,079 rows: exact intersection of official random/task/device/app train ID lists. 4,232 IDs in the union of official test lists are excluded.
- Every eligible raw annotation matched its published Git blob hash, episode ID, contiguous steps and length. Every converted action, goal, step instruction and prior-three-action history matched the raw source. Zero missing eligible screenshot files.
- Prepared training: 4,000 rows / 2,461 episodes. Development validation: 1,000 scored rows / 200 episodes, selected five per episode; 2,905 total screens in those episodes. Probe: 200 other train episodes. Episode intersections are empty, and prepared files match their manifests.
- Existing split metadata reports 58 dev meta-tasks, all present in training, 100 dev apps, none unseen in training, and five eligible devices. This is an in-domain development split inside official training, not an official held-out app/device/task test.

## Typing count verification

| Quantity | Actual current files |
|---|---:|
| Typing validation rows | 114 |
| Normalized target appears in goal | 48 |
| Target absent from goal | 66 |
| Target appears verbatim after normalization in I | 76 |
| Target appears in serialized prior H | 2 |
| Independent episodes | 97 |
| Episodes contributing in-goal / absent-goal strata | 45 / 59 |

The two episode strata overlap: their counts must not be summed as independent clusters. Per-example audit, including exact texts and flags, is audit/gui_odyssey_typing_validation.jsonl. Counts use casefold + whitespace collapse + substring, matching Stage 3; this is not a semantic test. Across all eligible typing rows: 6,596, with 4,523 literal argument occurrences in I and 2,482 in G.

## Screenshot duplicates and state identity

The matched train subset was compared against **all 2,905 screens in validation episodes**, including unscored steps. Images were byte-hashed, RGB-pixel-hashed with dimensions, and perceptually hashed with the repository's 256-bit dHash. Exact means identical decoded RGB pixels/dimensions; near means Hamming distance ≤2. This is conservative visual similarity, not proof of identical semantic state.

| Check | Count |
|---|---:|
| Matched training rows | 4000 |
| Validation-episode rows checked | 2905 |
| Exact RGB cross-split pairs | 11 |
| Validation rows with a near training match | 485 |
| Entire matched training episodes quarantined for pilot | 420 |
| Duplicate training image uses beyond first byte hash | 6 |
| Duplicate validation image uses beyond first byte hash | 25 |

The filename-only historical check did not establish image independence. Pair IDs are in audit/gui_odyssey_near_duplicates.jsonl and exact examples in audit/duplicate_audit.json. Quarantine affects Stage 4 pilot selection only; the old 4,000-example training file is NOT silently rewritten. The unused 59,163-step train pool has not received a complete pixel/near-duplicate audit, so replacement sampling requires a new audit. Sealed screenshots were not decoded for comparison; independence from their image content is not certified.

There is an episode app-name list, device/category/meta-task metadata and per-step filename. There is no independently validated persistent screen-state ID, active-app ID or complete element tree in the common adapter. Byte/pixel/perceptual hashes are audit keys, not state semantics. SAM2 boxes are generated proposals, not verified functional regions. In the audited GO image rows, 32 of 7105 differ from recorded device dimensions; use actual image dimensions and report orientation, not the device dimensions blindly. Invalid converted pointer/scroll actions found across eligible rows: 0.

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
