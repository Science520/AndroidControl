# Annotation QA — HOLD at Phase 1

## Observed results

Project 8 has **20/20 tasks with submissions**, but **21 submitted annotation objects**: Task 68 has annotations 57 and 58 plus one draft. Reviewer ID 1 (`annotator@localhost.local`) matches the retained local reviewer directory; native creation/update timestamps are saved unchanged. Earliest creation: 2026-11-15T10:48:56.820312Z; latest update: 2026-11-15T13:31:38.349259Z. This verifies account provenance, not a second independent human adjudicator or an external identity attestation.

All 20 original screenshots served by Label Studio match the frozen hashes; exact instruction strings and their UTF-8 hashes match. All 21 blue rectangles have finite positive extents, correct 1080×2400 original dimensions, zero rotation and in-bounds coordinates. No boxes were rounded, clamped, expanded or replaced. There are 20 distinct image hashes and 20 canonical exact-image duplicate clusters. Repeated episodes are expected by the preregistration, not automatically disqualifying: 9 episodes with 1–3 examples each. Nine application packages remain represented. Human contrasts per task are object=17, attribute=3; duplicate Task 68 annotations agree on object. These descriptive coverage counts would meet the numerical coverage minima if submissions were otherwise valid; they do not make the current export eligible.

**Every one of the 21 submissions selects functional_coverage=partial, but there are zero green verified_action_region rectangles and zero interaction-evidence records.** The reviewer notes repeatedly state that behavior has not been independently tested. The frozen schema defines partial as a nonempty independently verified subset of action regions; it does not mean partial confidence in screenshot-based target identity. Therefore no submission is valid under the frozen schema. Not_testable and visually_identified are compatible, but neither makes an empty functional subset verified. No missing evidence is counted as success.

## Required human resolution

| Task | Submitted annotation(s) | Drafts | Human contrast | Required resolution |
|---|---|---:|---|---|
| [68](http://127.0.0.1:8081/projects/8/data?task=68) | 57, 58 | 1 | object | Change partial to not_assessed if no interaction evidence; resubmit; explicitly resolve submissions 57/58 and draft without deleting historical evidence |
| [69](http://127.0.0.1:8081/projects/8/data?task=69) | 59 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit |
| [70](http://127.0.0.1:8081/projects/8/data?task=70) | 60 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit |
| [71](http://127.0.0.1:8081/projects/8/data?task=71) | 61 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit |
| [72](http://127.0.0.1:8081/projects/8/data?task=72) | 62 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit |
| [73](http://127.0.0.1:8081/projects/8/data?task=73) | 63 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit |
| [74](http://127.0.0.1:8081/projects/8/data?task=74) | 64 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit |
| [75](http://127.0.0.1:8081/projects/8/data?task=75) | 65 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit |
| [76](http://127.0.0.1:8081/projects/8/data?task=76) | 66 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit; review search-bar versus search-icon instruction mismatch |
| [77](http://127.0.0.1:8081/projects/8/data?task=77) | 67 | 0 | attribute | Change partial to not_assessed if no interaction evidence; resubmit |
| [78](http://127.0.0.1:8081/projects/8/data?task=78) | 68 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit |
| [79](http://127.0.0.1:8081/projects/8/data?task=79) | 69 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit |
| [80](http://127.0.0.1:8081/projects/8/data?task=80) | 70 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit |
| [81](http://127.0.0.1:8081/projects/8/data?task=81) | 71 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit |
| [82](http://127.0.0.1:8081/projects/8/data?task=82) | 72 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit |
| [83](http://127.0.0.1:8081/projects/8/data?task=83) | 73 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit |
| [84](http://127.0.0.1:8081/projects/8/data?task=84) | 74 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit |
| [85](http://127.0.0.1:8081/projects/8/data?task=85) | 75 | 0 | object | Change partial to not_assessed if no interaction evidence; resubmit |
| [86](http://127.0.0.1:8081/projects/8/data?task=86) | 76 | 0 | attribute | Change partial to not_assessed if no interaction evidence; resubmit |
| [87](http://127.0.0.1:8081/projects/8/data?task=87) | 77 | 0 | attribute | Change partial to not_assessed if no interaction evidence; resubmit |


For screenshot-only review, retain the intended blue box and visual decision, select visually_identified + not_testable, and set functional_coverage=not_assessed. Leave green regions empty. This is a proposed correction, not an automatic metadata rewrite or approval. All current submissions, draft contents and the database are already preserved in the new checkpoint/backup.

Task 68 cannot be resolved by silently choosing the latest record. The user must identify the authoritative submission and resolve the draft. Because history must be preserved, an explicit versioned human reconciliation record may be needed if both native submissions must remain; the current validator intentionally rejects multiple submitted annotations. Do not delete historical records just to satisfy a validator. Any reconciliation adapter must be documented/tested as a new annotation protocol version before inference; scoring thresholds stay unchanged.

## Instruction and visual-identity audit

Direct original-image spot checks were performed for 68, 76, 82 and 84, in addition to geometry/source checks for all 20. Task 68's Where2Go navigation item visibly supports the stylized wording, but its two boxes still need an authoritative human choice. Task 82's standalone plus floating action button is distinguishable from the smaller compound symbol in the Water card. Task 84 has both an app search icon and keyboard search key; the note explicitly selects the app control, which is a coherent interpretation, not a verified interaction outcome.

**Task 76 warrants explicit human resolution:** its exact instruction says “click on the search bar”; the screenshot shows a top-toolbar magnifying-glass icon and no search field. The submitted note explicitly substitutes this search entry point. That is an interpretation of a mismatched instruction, not proof of an unambiguous literal target. Recommend needs_context/rejected unless an independently documented pre-prediction review resolves that interpretation; do not rewrite the instruction or move the box automatically. This QA does not claim an exhaustive semantic approval of all other screenshots. Full semantic eligibility remains pending alongside the failed structural gate.

No near-duplicate-family equivalence is established beyond canonical exact-image clusters. Existing source hashes and exclusions against all pilot/prior-development episodes and their clusters remain frozen. No sealed labels were read for this QA. Tasks 58 and 62 retain unresolved exact-point/label outcomes; no new independent interaction evidence was supplied.

## Immutable checkpoint and execution

Checkpoint ID: `f6e92b47d4f6d27583402c847b103502e40c02010e928b6ef2442a0afffc4e19`. Location: `checkpoint/`, with full native tasks, project, reviewer directory, normalized-valid records (empty), validation details and a SHA256 manifest. Files are read-only, directory owner-only. This is an immutable **submitted-data snapshot**, not an approved inference dataset. A future corrected review must create a new checkpoint; do not overwrite this one.

All five database-content fingerprints (projects, tasks, annotations, drafts, predictions) are unchanged by QA. Original protocol, amendment and 425 historical file hashes verified. No inference, GPU query/allocation, holder change, Pancancer signal, new model download or training occurred. QA ran in server-side tmux ac_postannotation and completed with exit 0; exit 0 means audit completion, not annotation acceptance. The job has finished; no hidden automatic GPU continuation is running. Laptop disconnection cannot resolve the required human choices.
