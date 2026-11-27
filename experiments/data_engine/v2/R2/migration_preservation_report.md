# Migration and preservation report — review schema v2 (2026-11-20)

## Outcome

A **separate versioned project** was created instead of editing Project 11 in place.

| | Project 11 (unchanged) | Project 12 (new) |
|---|---|---|
| Title | ACL 2027 · AC relational candidates · 20261119 | ACL 2027 · AC relational candidates v2 · 20261120 |
| Tasks | 160 | 160 (same candidates) |
| Annotations / predictions | 0 / 0 | 0 / 0 |
| Drafts | 1 (task 198) | 0 |
| Label config SHA-256 | `2ad7882e1c97…` | `0d349e7fa194…` (`label_config.xml`) |

**Why not in place.** The rule was: update in place only if Project 11 has no annotations or drafts. Inspection found 0 annotations but **1 draft** (task 198, the Ok/PM example: two rectangles and a relation choice, created 2026-11-19 12:50 UTC by `annotator@localhost.local`). The new form renames the rectangle control and labels, so an in-place change could have orphaned that draft. Project 11 was therefore left exactly as it was.

## Preservation performed before any change

| Item | File (under `v2/R2/preservation/`) |
|---|---|
| Label Studio database, full copy (SQLite online-backup API, read-only source; integrity check `ok`; 4,907,008 bytes; SHA-256 `0343f051…b1d1d6`; file mode 0400) | `label_studio.before.sqlite3` |
| Per-project task / annotation / prediction / draft counts from that copy | `db_counts_before.json` |
| Project 11 full configuration | `project11_config_snapshot.json`, `project11_label_config.before.xml` |
| All 160 Project 11 tasks, including the draft's full content | `project11_tasks_with_drafts.json` |
| Task → screenshot SHA-256 map | `project11_task_image_hashes.json` |
| Titles, counts and label-config hashes of Projects 1–11 | `projects_before.json` |

Counts before: annotations in Projects 1, 2, 3, 5, 6, 7, 8 (20, 1, 1, 4, 20, 10, 21); predictions in 3, 5, 6; drafts in Project 8 (1) and Project 11 (1).

## Migration checks (all asserted by `migrate.py`)

- New config accepted by Label Studio's validator before creation.
- All 160 tasks imported; every original task field is identical to Project 11. Four fields were added: `machine_box_a_text`, `machine_box_b_text`, `schema_version`, `migrated_from`.
- 320 served images (original and partner screenshot per task) match their recorded SHA-256. No image file was modified; the proposal overlays are the same files as before.
- Projects 1–11: titles, task / annotation / prediction counts and label configs identical before and after. Project 11's draft content identical.

## What changed in the form

| | Project 11 | Project 12 |
|---|---|---|
| Box questions | one per side, 3–4 options mixing target and geometry | **target correctness** (8 options) and **geometry** (6 options), separately for A and B |
| Human rectangle labels | `A_target`, `B_target` | `A_human_corrected`, `B_human_corrected` (distinct colours from the machine boxes) |
| Machine box | drawn on a copy | drawn on a copy **and** printed as pixel coordinates; stored only in task data |
| Guidance | one line | seven numbered rules at the top of every task |
| Exported choice values | option text | stable codes (e.g. `correct_but_overinclusive`) |

## Storage of original vs corrected geometry

| Required item | Where it lives |
|---|---|
| Original machine box | task data `proposed_box_a_xyxy_px`, `proposed_box_b_xyxy_px` (import-time, not editable from the form) |
| Corrected human box | annotation result `human_corrected_box` (rectangle, percent + original size) |
| Screenshot SHA-256, original dimensions | task data `image_sha256`, `image_width`, `image_height`; dimensions repeated in each rectangle |
| Reviewer identity, timestamp | annotation `completed_by`, `created_at`, `updated_at` |
| Target and geometry decisions | annotation results `a_/b_target_localization`, `a_/b_box_geometry` |

`export_normalize.py` joins these into one record per annotation with the machine and human boxes under different keys and `functional_click_region: "not_assessed"`. Nothing converts a corrected box into a click region.

## Validation

`test_schema.py`: **35 of 35 checks pass** (`schema_validation_results.json`). The live round trip ran in a separate project, **Project 13 "TEST ONLY · AC relational v2 schema check"**, holding one copy of the Ok/PM task and one synthetic annotation submitted through the API. On it:

- B target exported as `correct_but_overinclusive`, B geometry separately as `overinclusive`;
- a tight PM rectangle [765, 662, 850, 722] round-tripped in original pixels;
- the machine B box stayed [644, 560, 968, 819]; it contains the PM box and is 16.5× its area.

Project 13 is synthetic and can be deleted; I left it as evidence. Project 12 has no annotation.

**Not verified:** that a choice clicked in the browser exports the code rather than the option text. The round trip submitted codes through the API. Label Studio documents `alias` as the exported value, but check the first real export.

## Not done, by instruction

No relation approved. No training started. Sealed pilot untouched. No downstream eligibility rule changed: nothing yet consumes the new fields.

## Addendum, 2026-11-20 08:00 UTC — form screenshots and live browser export

**Screenshots** (`screenshots/`, headless Chromium, viewing only, nothing submitted):

| File | Shows |
|---|---|
| `before_project11_de2_001.png`, `before_project11_de2_001__questions.png` | old form, Project 11, candidate `de2_001` (task 199; not the draft task 198) |
| `after_project12_de2_001.png`, `after_project12_de2_001__questions.png` | new form, Project 12, same candidate (task 359) |
| `after_project12_example_ok_pm.png`, `after_project12_example_ok_pm__questions.png` | new form, Project 12, Ok/PM example (task 358) |

The `__questions` files are crops of the question block from the full-page captures. The two Project 12 captures show the
reviewer's own submitted answers, because annotations 79 (task 358) and 80 (task 359) had been submitted in the browser
at 07:25 and 07:30 UTC, before the captures (07:59 UTC).

**State after the captures** (read-only SQLite query): annotations 79 and 80 have `updated_at` equal to their creation
time; Project 12 has no drafts; Project 11 still has 0 annotations and draft 127 on task 198, last updated
2026-11-19 12:53:59; task counts 160 / 160 / 1 for Projects 11 / 12 / 13.

**Browser export path, now verified on real annotations.** `project12_export_live.json` is the JSON export of
Project 12 and `project12_normalized_live.json` its normalised form (2 records). Choices clicked in the browser export
the alias codes (for example `correct_but_contains_multiple_controls`, `overinclusive`), not the option text. Human
rectangles carry `original_width`/`original_height` 1080×2160 and convert to original pixels; machine boxes are
unchanged (task 358: machine B `[644, 560, 968, 819]`, human B `[756.5, 656.6, 856.4, 725.6]`).

**Capture environment.** The host has no browser. Playwright, Chromium and the Ubuntu libraries Chromium needs were
unpacked into the session scratch directory only (nothing installed system-wide). Label Studio emits asset URLs for the
reviewer tunnel port 8081, which is not open on the host, so `screenshot_forms.py` serves those requests from port 8080.
