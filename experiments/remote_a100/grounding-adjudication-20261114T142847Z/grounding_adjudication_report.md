# Grounding adjudication report

Adjudicated 2026-11-14, using saved evidence only. **The frozen result remains 10/10 valid V2 outputs and 7/10 exact approved-box hits.** All seven hits are supported by visible target identity, not merely numerical overlap. The three box misses do not justify three definite semantic grounding failures: Task 58 has strong independent clickable-row evidence; Task 61 visibly selects the wrong screen region/control; Task 62 has verified shared-parent evidence but an unresolved label-tap outcome.

**Decision:** V2 is suitable as a frozen candidate for a fresh, independently annotated development validation. **Do not proceed to the sealed 19-group pilot yet.** This retrospective audit is not fresh validation, and control-region policy needs to be specified prospectively. This is a recommendation about readiness, not a claim that a numerical pilot acceptance threshold was previously specified.

## Evidence preservation and method

This new review reproduces the checks from the [earlier adjudication](../grounding-adjudication-20261114T124723Z/grounding_adjudication_report.md), which remains unchanged. The earlier report was used as a draft; all ten screenshots and both recorded transitions were visually reinspected, and source/annotation/parser checks were rerun into this directory on 2026-11-14 at 14:29 UTC. This is a reproduced assistant review, not a second independent human adjudication. Python bytecode writes were disabled and CUDA devices hidden during verification.

Inputs are the sibling directories [original evaluation](../native-eval-20261114T112308Z/) and [V2 parser audit](../native-parser-audit-20261114T113243Z/). All outputs here are new. No inference, model download, training, app interaction, GPU command, process signal, service restart, or annotation write was performed. Pancancer and GPU processes were not touched. The sealed pilot examples/labels were not inspected for this adjudication.

[Verification log](verification.log) and [verification results](verification_results.json) record:

- All 192 files in both previous run directories hashed before and after, unchanged. Their historical manifests independently verified 73 and 115 listed files, respectively.
- All ten saved human annotation object hashes checked against review_validation.json. Exact pixel boxes recomputed from the submitted percentage rectangles and matched without rounding, widening, or replacement.
- All ten original source record SHA256 values verified against the episode manifests. Protobuf records decoded using the existing Google protobuf bindings, without TensorFlow/model loading. Original instructions matched exactly; decoded source screenshot RGB pixels matched the inference images. Saved accessibility trees matched their source-record bytes and freshly decoded JSON.
- All ten raw response strings matched the parser audit byte-for-byte as strings. The saved V2 parser was imported and applied to those saved strings; no model was invoked. Only one outer JSON fence was stripped. No numeric repair, rounding, coordinate clamping, target snapping, or coordinate reinterpretation occurred.

[All examples](all_examples.json) retains full-precision boxes, points, exact raw strings, image hashes, source actions, and containing accessibility nodes. [Source hashes](source_hashes_before.json), [additional source hashes](additional_source_hashes.json), and [unchanged verification](source_unchanged_verification.json) provide the audit trail. Screenshot links below are byte-identical copies of original evaluation PNGs. Existing overlays were not used as sole evidence; each original screenshot was directly inspected. This is an assistant adjudication supported by source data, not a new independent human approval.

## Coordinate convention

For every example, original dimensions are **1080 × 2400**; processor dimensions are **672 × 1484** (width × height). The recorded grid is `[1, 106, 48]`, with 14-pixel patches: width 48×14 and height 106×14. The saved inference implementation obtains these dimensions from the actual processor grid. The original-pixel point is `(x × 1080/672, y × 2400/1484)`. Independent axis scaling is required; a single approximate aspect-ratio multiplier was not used. Boxes are `[left, top, right, bottom]` in original pixels. Every hit is strictly interior, so inclusive versus half-open box edges cannot change these results. Reported numerical values below retain stored precision.

## All ten examples

### Task 58 — miss

Exact original instruction: **click on similar product**

[Original screenshot](screenshots/task-58.png) · Example `ac-0299abda112efe53265e33cb` · Episode 1018 · Human annotation 47.

- Approved box: `[964.7577092511012, 1419.3832599118944, 1078.4140969162995, 1530.3964757709252]`.
- Recovered processor point: `[305, 912]`; original-pixel point: `[490.17857142857144, 1474.9326145552561]`.
- Exact-box containment: **outside**. Dimensions: 672×1484 processed; 1080×2400 original. No coordinate repair or clamping.

The approved box encloses the blue right chevron for Similar Products. The point falls on white space after the heading text, above the product cards, in the same heading row. Visually this is not a product card or the chevron. Independent source evidence identifies the entire row as clickable; see detailed adjudication below.

Exact raw model response (outer fence preserved):

````text
```json
{
    "point_2d": [305, 912]
}
```
````

### Task 59 — hit

Exact original instruction: **Click on the Cruises section**

[Original screenshot](screenshots/task-59.png) · Example `ac-10ccf5e92358f6c5607dbfb0` · Episode 477 · Human annotation 48.

- Approved box: `[77.67857142857142, 776.7857142857143, 249.10714285714286, 953.5714285714286]`.
- Recovered processor point: `[95, 530]`; original-pixel point: `[152.67857142857142, 857.1428571428571]`.
- Exact-box containment: **inside**. Dimensions: 672×1484 processed; 1080×2400 original. No coordinate repair or clamping.

Cruises is the ship icon and label at the left of the second category row, distinct from Hotels, Flights, Trains and the neighboring Trip Planner. The box covers the Cruises icon/label region; the point lands on the ship icon. Instruction, visible identity and box agree. Source tree node 133 is the containing clickable category entry. Genuine visible target hit.

### Task 60 — hit

Exact original instruction: **Click on the Gmail icon on the bottom left corner of the screen.**

[Original screenshot](screenshots/task-60.png) · Example `ac-183f94e6059387a69c4f17e6` · Episode 255 · Human annotation 49.

- Approved box: `[48.21428571428567, 2086.6071428571436, 225.00000000000003, 2258.035153753882]`.
- Recovered processor point: `[83, 1350]`; original-pixel point: `[133.39285714285714, 2183.288409703504]`.
- Exact-box containment: **inside**. Dimensions: 672×1484 processed; 1080×2400 original. No coordinate repair or clamping.

The foreground Android share sheet has Gmail at bottom left, followed by Messages, Drive and Files. The box encloses the Gmail icon; the point lies within that icon. The location qualifier and recognizable Gmail mark distinguish it from the other apps. Genuine visible target hit; no live app-launch outcome was tested.

### Task 61 — miss

Exact original instruction: **Click on the more icon at the top left corner of the screen.**

[Original screenshot](screenshots/task-61.png) · Example `ac-199a63e49dc33d80cf4e2876` · Episode 557 · Human annotation 50.

- Approved box: `[32.14285714285714, 329.4642857142857, 112.5, 407.14285714285717]`.
- Recovered processor point: `[50, 130]`; original-pixel point: `[80.35714285714286, 210.24258760107816]`.
- Exact-box containment: **outside**. Dimensions: 672×1484 processed; 1080×2400 original. No coordinate repair or clamping.

The approved box encloses the circular horizontal-ellipsis icon at the upper left of the white Morning Yoga session panel. The point instead falls on the square-outline icon with a red badge in the dimmed background toolbar, above the panel. These are visibly different controls; see detailed adjudication below.

Exact raw model response (outer fence preserved):

````text
```json
{
  "point_2d": [50, 130]
}
```
````

### Task 62 — miss

Exact original instruction: **Select the Difficulty level as Easy**

[Original screenshot](screenshots/task-62.png) · Example `ac-19e11bc7396e132ff6fc5adb` · Episode 276 · Human annotation 51.

- Approved box: `[913.392857142857, 918.75, 1044.642857142857, 1031.25]`.
- Recovered processor point: `[59, 603]`; original-pixel point: `[94.82142857142857, 975.2021563342319]`.
- Exact-box containment: **outside**. Dimensions: 672×1484 processed; 1080×2400 original. No coordinate repair or clamping.

The box encloses the right-hand checkbox in the Easy row. The point is on the visible Easy label to its left, not on Moderate, Hard, or the adjacent information icon. Source evidence establishes a shared clickable parent; actual label-tap effect remains unresolved.

Exact raw model response (outer fence preserved):

````text
```json
{
    "point_2d": [59, 603]
}
```
````

### Task 63 — hit

Exact original instruction: **Click on suggestion email.**

[Original screenshot](screenshots/task-63.png) · Example `ac-1b505a6af5ddea31bb2fdca4` · Episode 858 · Human annotation 52.

- Approved box: `[34.82142857142857, 586.6071428571428, 913.392857142857, 747.3214285714286]`.
- Recovered processor point: `[305, 400]`; original-pixel point: `[490.17857142857144, 646.9002695417789]`.
- Exact-box containment: **inside**. Dimensions: 672×1484 processed; 1080×2400 original. No coordinate repair or clamping.

The recipient suggestion appears below the To input, with an orange avatar and dbwscratch.test.id7@gmail.com. The box covers this suggestion row, and the point lies on its first email text line, not the To input above. The instruction names the suggestion, which is visually distinct. Source node 57 is its clickable row. Genuine visible target hit.

### Task 64 — hit

Exact original instruction: **Click on All lists at the top of the screen**

[Original screenshot](screenshots/task-64.png) · Example `ac-1d1eaefb29c60a222185ca8a` · Episode 798 · Human annotation 53.

- Approved box: `[163.39285714285714, 171.42857142857142, 752.6785714285714, 257.1428571428571]`.
- Recovered processor point: `[305, 139]`; original-pixel point: `[490.17857142857144, 224.7978436657682]`.
- Exact-box containment: **inside**. Dimensions: 672×1484 processed; 1080×2400 original. No coordinate repair or clamping.

The expanded list menu shows All Lists in its top highlighted row above Default, Personal and Shopping. The box covers that row and the point is in the All Lists text view (node 12), within clickable parent 3. The instruction and target agree. Genuine visible target hit.

### Task 65 — hit

Exact original instruction: **Click on the first train.**

[Original screenshot](screenshots/task-65.png) · Example `ac-1e016ddb1faafacc7e1699ea` · Episode 738 · Human annotation 54.

- Approved box: `[56.25, 833.0357142857143, 1036.6071428571427, 999.1071428571429]`.
- Recovered processor point: `[350, 590]`; original-pixel point: `[562.5, 954.177897574124]`.
- Exact-box containment: **inside**. Dimensions: 672×1484 processed; 1080×2400 original. No coordinate repair or clamping.

The first actual train itinerary is the top white result row: Intercity, 86 min, 16:05 (On time), toward Vlissingen. The box covers this first result, and the point falls on its departure/description line, above the second itinerary. Source tree node 36 is that clickable result row. This is a genuine hit for the approved first-itinerary interpretation; it is not an accidental overlap with a different result. A source-action discrepancy is disclosed below.

### Task 66 — hit

Exact original instruction: **click on the set goal option**

[Original screenshot](screenshots/task-66.png) · Example `ac-2fc82dfffb380caafde0bc74` · Episode 135 · Human annotation 55.

- Approved box: `[728.5714285714286, 152.67857142857142, 950.8928571428571, 251.78571428571428]`.
- Recovered processor point: `[520, 130]`; original-pixel point: `[835.7142857142857, 210.24258760107816]`.
- Exact-box containment: **inside**. Dimensions: 672×1484 processed; 1080×2400 original. No coordinate repair or clamping.

Set goal is the blue text action at upper right of the Heart Points screen, distinct from the overflow dots, close button and plus/minus controls. The box encloses Set goal; the point is on its text and within clickable text node 21. Genuine visible target hit.

### Task 67 — hit

Exact original instruction: **Click on the done button.**

[Original screenshot](screenshots/task-67.png) · Example `ac-32ea906595089c450f877aee` · Episode 1058 · Human annotation 56.

- Approved box: `[573.2142857142856, 1384.8214285714287, 1007.142857142857, 1489.2857142857142]`.
- Recovered processor point: `[490, 885]`; original-pixel point: `[787.5, 1431.266846361186]`.
- Exact-box containment: **inside**. Dimensions: 672×1484 processed; 1080×2400 original. No coordinate repair or clamping.

The foremost repeat-settings dialog has a red Cancel button and blue Done button. The box encloses Done, and the point lies on its label, within clickable Button node 16. The background SAVE button is outside the target. Instruction, target and point agree. Genuine visible target hit.

### Qualification for Task 65

The historical source action is `(540,704)`, on the Train+ banner above the first itinerary, whereas the later human-approved box and model point select the first itinerary. This discrepancy was discovered by source verification and is not hidden. The visible first itinerary is a clear, coherent interpretation of “Click on the first train,” and the point hits that exact approved control. Thus it remains a genuine reviewed-target hit, with an instruction/source-action interpretation caveat. The source action is reference evidence, not authority to replace the frozen human approval. Future annotation instructions should distinguish the Train+ mode/banner from the first train result. The other six hits have no comparable visible identity conflict identified in this review. None of the seven hits is claimed to demonstrate successful end-to-end app execution.

## Detailed miss adjudication

### Task 58: Similar Products

**Observed:** The instruction requests the Similar Products affordance. The approved box surrounds the blue right chevron at that heading. The predicted point is on visually blank white space after the rendered heading text, at the same vertical level; it is 474.5791378225298 original pixels left of the nearest approved-box edge. It is not a shoe image. The screenshot alone cannot establish that the blank part of the row is inert.

**Independent evidence:** The original episode's accessibility tree, verified against raw source-record bytes, gives window 192/node 176 a clickable ViewGroup covering `[0,1404,1080,1551]`. Its children are text node 302 (“Similar Products,” bounds `[42,1450,996,1505]`) and chevron ImageView node 303 (`[996,1446,1059,1509]`). Neither child is independently marked clickable. Both the model point and source demonstration point `(518,1477)` lie within that parent. The model point is only about 28 pixels from the demonstration point, but proximity alone is not the proof: the shared parent and the recorded transition supply the substantive evidence.

The [recorded next screenshot](source_evidence/task-58-next-screenshot.png) shows a Similar Products listing after that source action. [Source sequence](task58_source_sequence.json) and [verified tree](source_evidence/task-58-tree.json) preserve this evidence. The transition documents successful activation from a nearby blank area in the row; it is not a replay of the exact model point.

**Adjudication:** Primary `clickable_region_ambiguity`. There is a measured `spatial_localization_error` relative to the narrow approved chevron rectangle, but a definite wrong-target interpretation is not supported. The accessible control and source demonstration strongly support the intended Similar Products row. Exact model-point execution remains `unresolved`. `instruction_ambiguity` is secondary: the short singular wording could refer to a product card or the section, but the section interpretation is coherent and supported by the source transition. Do not label this a proven `target_identification_error`; do not change the box or promote the miss to a hit.

### Task 61: foreground more icon versus background toolbar

**Observed:** The intended target is the circular horizontal-ellipsis icon at the upper left of the foreground Morning Yoga session panel. It is visually distinguishable from the dimmed toolbar above and the background ellipsis on the right. The approved box selects this foreground more icon. The predicted point `(80.35714285714286,210.24258760107816)` is above it, on the dimmed background square-outline icon with a red badge. It is 119.22169811320754 pixels above the nearest approved-box edge. The source demonstration `(71,372)` is within the approved foreground icon.

**Adjudication:** Observable `spatial_localization_error` with a plausible `target_identification_error` (confusing a top-left background icon with the active panel's more control). A vertical localization failure after recognizing the intended icon is also possible; the response contains no reasoning that separates these internal causes. `instruction_ambiguity` is a weaker contributing hypothesis because “top left corner of the screen” is less precise than “upper left of the open panel,” but the more-icon shape and foreground context favor the approved target. This is the clearest visible wrong-control selection of the three. The source accessibility tree is coarse at this point and supplies only a large generic clickable View, so it cannot establish what an actual tap there would do. No alternate acceptable target is asserted.

### Task 62: Easy label and checkbox

**Observed:** “Select the Difficulty level as Easy” asks to select the Easy filter; it does not explicitly demand tapping the square glyph. Easy, Moderate and Hard are separately labeled and visually distinguishable. The approved box surrounds the Easy checkbox on the right. The model point lies on the Easy text at left, 818.5714285714284 pixels left of the approved box. It is not on the small information icon. This establishes a box miss and correct visible option identity; it does not establish click success or failure.

**Independent source verification:** Episode 276, observation index 8, source record index 11 in `gs://gresearch/android_control/android_control-00015-of-00020`. The locally retained raw Example has SHA256 `e74cda8fdaac6b4de6d97669efb35152c2c4682a60600d4152cde8b7cbce2ebb`. Its instruction and screenshot were verified against this example, and its embedded accessibility bytes exactly match `data/canonical/trees/906993cb0712128656d20f7d-8.pb`. The original parsed JSON was independently regenerated from those bytes. Package identity in the tree is `com.alltrails.alltrails`; it is not guessed from the screenshot. The import metadata marks the full upstream shard object unverified, so this is verified local record consistency, not a new full-shard authenticity attestation.

[Verified nodes](task62_independent_nodes.json), all in application window 600:

| Node | Role | Original bounds | Recorded properties |
|---|---|---|---|
| 58 | Easy row, ViewGroup | `[42,899,1038,1026]` | Clickable, enabled, visible, action 16; children 71,72,73 |
| 71 | Easy TextView, `txtName` | `[42,950,135,1008]` | Enabled/visible; not independently clickable |
| 72 | Information ImageView, `imgMoreInfo` | `[167,937,251,1021]` | Separately clickable; action 16 |
| 73 | CheckBox, `cbxInput` | `[922,931,1038,1026]` | Clickable/checkable, enabled/visible; initially unchecked; action 16 |

The prediction is inside node 71 and parent 58, outside nodes 72 and 73. **Label and checkbox provably belong to the same clickable row hierarchy.** They are distinct child views; sharing that parent does not by itself prove identical event handlers or effects. In particular, the information icon is also a child and has its own action. Treating all children of a row as interchangeable would be unsound.

Android's primary documentation defines `isClickable` as the node's clickability and ACTION_CLICK as its click action. This supports interpreting the metadata as evidence of a clickable row, but does not reveal this app's handler or guarantee coordinate-tap behavior: [AccessibilityNodeInfo](https://developer.android.com/reference/android/view/accessibility/AccessibilityNodeInfo) (consulted 2026-11-14).

**Recorded behavior:** The original action was `(966,976)`, inside the checkbox, not the label. The [next original screenshot](source_evidence/task-62-next-screenshot.png) shows Easy checked and “See 196 trails”; the next tree marks checkbox 73 checked. [Source sequence evidence](task62_source_sequence.json) verifies that transition. It supports the checkbox's function but cannot verify the label tap. The source trace contains no counterfactual tap at the recovered model point for this state.

**Replay availability:** No matching APK/replay fixture was found in the searched project file inventory and `adb` is unavailable on PATH. The retained source episode is an observational trace, not a running app. No app was installed, launched, or interacted with. Generic Android behavior or the current AllTrails version cannot establish the effect in this captured version/state.

**Adjudication:** `unresolved` interaction outcome, with strongly evidenced `clickable_region_ambiguity`. The option identity Easy is correct visually. A checkbox-only `spatial_localization_error` remains true for the frozen geometric metric; a functional localization failure is conditional on an unverified label-tap outcome. `target_identification_error` is not supported. `instruction_ambiguity` is not needed to explain this case: the desired option is clear; the acceptance region is the uncertainty. The box remains unchanged and the prediction remains a miss. No enlarged rectangle or alternative “corrected accuracy” is reported.

## Error taxonomy and limits

| Category | Meaning here | Application |
|---|---|---|
| `target_identification_error` | Selecting a different visible object/control from the requested one | Plausible for 61; not established for 58 or 62 |
| `spatial_localization_error` | Misplacing the point relative to the intended control; a box miss alone does not establish functional localization failure | 61 has clear wrong-control placement; 58/62 have geometric misses but functional localization errors are unproven |
| `clickable_region_ambiguity` | Approved visual box may represent less than the functional control | Strong source evidence for 58 and 62 |
| `instruction_ambiguity` | More than one reasonable interpretation of wording/context | Secondary hypothesis for 58 and 61; qualification for hit 65 |
| `unresolved` | Available evidence cannot establish the predicted tap's effect or internal cause | Mandatory outcome for 62; exact-point execution untested for 58; internal cause uncertain for 61 |

These are overlapping explanations, not mutually exclusive counts. Do not sum them as error totals. Geometry, visible identity, accessibility hierarchy and actual interaction are separate evidence levels. The audit verifies the first three where available; it does not manufacture the fourth.

## Readiness decision and additional evidence

**V2: suitable for fresh development validation, not yet validated for pilot release.** The fence adapter recovers the saved numeric outputs without modifying localization; all ten points are in range and the saved transform is consistent. Seven visible target hits show meaningful grounding on this development sample. But V2 was selected after seeing these outputs, ten examples are small, and these same examples are now adjudication/development evidence. Reusing them cannot count as an independent validation of the chosen protocol.

**Sealed 19-group pilot: hold.** First freeze V2 parser/hash, prompt, processor settings and the scoring rule; conduct a fresh development validation from nonpilot episodes and duplicate clusters with annotations approved before predictions are seen. Predeclare sample coverage and go/no-go criteria, including output validity, exact-box performance and treatment of ambiguous controls. No numerical acceptance gate is invented from the current 7/10 result. If fresh validation meets that predeclared gate, a one-shot sealed pilot can then be considered. No such run is authorized or started by this report.

Additional data/annotations needed:

1. For Task 62, a matching-version/state replay or version-linked app implementation evidence showing the Easy row/label handler toggles the same checkbox. A replay should reset identical state, separately tap the recovered label location and checkbox, and capture before/after checked state and resulting filter. Save app version, screenshot hash, tap coordinates and hierarchy/video. Without this, retain unresolved.
2. For Task 58, exact-point replay would settle the remaining execution uncertainty; the retained source demonstration already establishes a nearby blank-row activation. Preserve this new finding for prospective control-region policy rather than altering the old box.
3. Fresh human labels should distinguish the visible glyph box from any independently verified functional region, allow multiple regions only when verified, and identify separate child actions such as info icons. Keep these as separate versioned annotations/metrics approved without model outputs. Do not broaden the ten frozen rectangles.
4. Include independent development cases with checkbox labels, clickable rows, small chevrons, foreground/background menus, similar icons, email suggestions and ordered results. Clarify active-panel wording and the Task 65 banner/result distinction prospectively. Retain episode/image-cluster separation from the sealed pilot.
5. Obtain an independent human review of this adjudication, especially the 58/62 distinction between geometric misses and possible successful control activation. An assistant's new explanation does not replace human annotation approval.

The original V1 and V2 metrics remain historical facts in their original directories. This report adds evidence and a readiness recommendation; it does not revise either evaluation.
