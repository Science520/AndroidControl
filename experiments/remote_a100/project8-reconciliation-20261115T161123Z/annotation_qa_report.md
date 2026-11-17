# Project8 annotation QA reconciliation

Observed result: 20 final reconciled records; 19 retain human approval and Task76 is needs_context by explicit user instruction. Task68 uses annotation58 by explicit user choice of the newer submission. No automatic latest-version policy is used. All 20 final functional_coverage values are not_assessed, all interaction_testability values are not_testable, and all verified_action_region and interaction_evidence arrays are empty. Nineteen visual identities are supported; Task76 is ambiguous against the literal instruction. Its blue rectangle remains present and unchanged.

## Authority, history and canonical use

The user personally reviewed all screenshots for visual identification and explicitly authorized metadata correction, newer Task68 selection and Task76 needs_context. The adapter does not create a new human submission or forge its identity/timestamp. Reconciliation time and assistant execution are recorded separately from the original reviewer and submission times. The 19 existing approvals are inherited; the only decision change is the user-directed needs_context.

A full online SQLite backup precedes changes (private/before.sqlite3). All 20 tasks, annotation IDs57–77, and draft106 remain unchanged in the live database and are preserved in checkpoint/native_tasks.json. This includes both57 and58. No native annotation is overwritten or deleted. The canonical result is checkpoint/canonical_development.json plus hash-bound checkpoint/reconciliation.json, not an unqualified Label Studio export. Historical entries in Label Studio therefore still display partial/approved; these are historical values, not the final reconciled metadata. Future scoring must use this canonical checkpoint, and exclude Task76. The derived single-source projection exists only for schema validation; it is not imported into Label Studio and does not delete drafts.

## Validation and limitations

All20 image hashes, exact instruction hashes (including spelling and trailing spaces), served-image hashes, source observation hashes and raw record hashes match the frozen candidate manifest. Each screenshot is1080x2400. All21 submitted rectangles and draft106 are finite, positive, nonrotated and in bounds. All original annotation timestamps parse and source reviewer ID1 (annotator@localhost.local) is retained. Source submission timestamps span2026-11-15T10:48:56.820312Z–2026-11-15T13:31:38.349259Z. No required final fields are missing. No blue geometry or instruction was edited; no repair, rounding or clamping was used in canonical conversion. Pixel values below are rounded for display only.

Source screenshots were visually inspected with exact instructions and annotation positions; the semantic findings below are observations, not inferred clickability. Some visual boxes cover rows/cards including secondary subcontrols (69,72,78). These remain approved visual extents, not verified functional regions. Missing app interaction evidence is appropriate for this visual-only scope and is never counted as functional success. No accessibility parent-child relationship is treated as interaction evidence. Old Tasks58 and62 remain unresolved for their previously disputed exact interactions.

There are no byte-identical screenshots. Related screens repeat within episodes; these are not independent samples. Coverage and uncertainty must use episode grouping. Exclusion against the frozen pilot/old-development episode and exact-image cluster lists passes; this does not certify exhaustive perceptual near-duplicate absence. Nine apps and two contrast categories do not establish broad GUI diversity. App identity inherits source package provenance; installed application versions are not verified.

## Task68 comparison

[Side-by-side original screenshots, rectangles, notes and timestamps](review/task68_comparison.html). [Full original version content](review/task68_original_versions.json).

Annotation57: created10:48:56.820312Z, updated10:48:56.820333Z. Annotation58: created11:17:20.039962Z, updated11:17:20.039976Z. Draft106: created10:54:03.783800Z, updated10:54:03.783814Z, attached to57 (all dates2026-11-15 UTC). Draft result equals57 exactly. Compared with57,58 changes the blue box, result IDs and status from visually_identified to visually_identified + not_testable; notes, approval, contrast and partial value agree. No boxes are averaged or expanded. The explicitly selected58 geometry is copied exactly into the final record;57 and draft106 are preserved.

## Task76 context

[Original screenshot, rectangle and source details](review/task76_context.html). Exact instruction: "click on the search bar". Source: episode457, AJIO, example ac-8befccd654afc44ad200aa83; exact step, source paths and hashes are in review/task76_source.json. The image shows a magnifying-glass toolbar icon, not an expanded search field. No rewrite or source correction is justified. User decision: needs_context. Retain rectangle, exclude from approved validation until independently clarified in a new version.

## All20 visual audits

| Task / source annotation | Exact instruction | Visual rectangle x1,y1,x2,y2 (pixels) | Final decision | Human contrast | Observed target and distinction |
|---|---|---|---|---|---|
| 68 / 58 | Click on the where to go option. | 441.964, 2204.464, 656.250, 2325.000 | approved | object | Where2Go bottom navigation item is a stylized spelling of Where to Go. Both submitted boxes identify it; use58 only by explicit user choice. |
| 69 / 59 | Click on Madagascar Palm | 40.171, 308.035, 1050.000, 543.751 | approved | object | Madagascar Palm is the top plant row, visually distinct from Abyssinian Banana. Box covers the plant row including checkbox; no claim that its whole extent is clickable. |
| 70 / 60 | Click on three dots of Office Work recording | 942.857, 747.321, 999.107, 841.071 | approved | object | Three-dot menu at the right of Office Work recording; distinct from Recording_3 and the toolbar menu. |
| 71 / 61 | Click on Add button at the bottom right of the screen | 543.750, 2145.536, 1047.321, 2298.214 | approved | object | Black Add button at bottom right; distinct from Select size at bottom left. |
| 72 / 62 | Click on the printed denim jacket | 21.429, 554.464, 533.036, 1553.571 | approved | object | Top-left Printed denim jacket product card and name match the instruction; distinct from neighboring Denim jacket. Card contains a heart subcontrol; broad visual extent does not establish equivalent actions throughout. |
| 73 / 63 | Tap on general present on the screen. | 144.643, 308.036, 616.071, 439.286 | approved | object | General text row below Settings; distinct from Events from Gmail. |
| 74 / 64 | Tap on the three lines present at the upper left corner of the screen. | 40.179, 166.071, 131.250, 267.857 | approved | object | Hamburger icon at upper left; distinct from the month dropdown arrow and other toolbar icons. |
| 75 / 65 | Click on save option at the bottom of the screen | 50.893, 2158.929, 1031.250, 2284.821 | approved | object | Green Save button at bottom of plant-selection screen. |
| 76 / 66 | click on the search bar | 707.143, 150.000, 811.607, 259.821 | needs_context | object | No expanded search field visible. Rectangle encloses toolbar magnifying-glass icon. Literal search bar correspondence unresolved; explicit user needs_context decision retained. |
| 77 / 67 | Click on the wildlife option. | 859.821, 1004.464, 1031.250, 1119.643 | approved | attribute | Wildlife category chip; distinct from Beach, Food, Relaxation and Hills & Mountains. |
| 78 / 68 | Open the LenovoIdealPad Flex 5 product | 554.464, 1304.472, 1047.321, 2016.972 | approved | object | Bottom-right Lenovo IdeaPad Flex5 14ALC05 product card; Flex5 distinguishes it from other IdeaPad5 items. Original instruction spelling LenovoIdealPad preserved. Card includes heart subcontrol; no full-card action claim. |
| 79 / 69 | Click on Delete  | 800.893, 1333.929, 972.321, 1422.321 | approved | object | Foreground DELETE confirmation button; distinct from CANCEL and dimmed background controls. |
| 80 / 70 | Click on the bag icon at the top right corner of the screen  | 932.143, 166.071, 1058.036, 265.179 | approved | object | Top-right shopping bag icon with badge1; distinct from heart below and Add button at bottom. |
| 81 / 71 | Click on Delete option | 88.393, 1234.821, 707.145, 1358.036 | approved | object | Delete row in foreground Office Work.m4a menu; distinct from Rename, Set as and Open with. |
| 82 / 72 | Click on plus icon | 889.286, 1939.286, 1036.607, 2086.607 | approved | object | Standalone plus button at lower right of Blossom screen; distinct from composite light/plus icon on plant card. |
| 83 / 73 | click on the directions button | 83.036, 2148.214, 999.107, 2279.464 | approved | object | Green Directions button in Aravali Biodiversity Park bottom card; distinct from location and layers icons. |
| 84 / 74 | click on the search icon | 900.000, 166.071, 999.107, 262.500 | approved | object | App search icon in upper-right toolbar; distinct from keyboard search key. |
| 85 / 75 | Click on the Traveller Stories option. | 594.643, 308.036, 1028.571, 391.071 | approved | object | Traveller Stories tab near top; distinct from Discover Places and search field. |
| 86 / 76 | Tap on the bicycle option | 827.679, 425.893, 1058.036, 522.321 | approved | attribute | Bicycle travel-mode option with 3hr28 duration; distinct from walking, motorbike, transit and car. |
| 87 / 77 | Tap on the show week number. | 870.536, 1071.429, 1058.036, 1186.607 | approved | attribute | Show week number toggle aligned with its label; distinct from Show declined events and other settings toggles. |

## Coverage and gate

19 approved,9 episodes,9 applications;16 object and3 attribute examples. Maximum3 examples per episode. The pre-registered coverage gate passes (at least18 approvals,8 episodes,7 apps, maximum3 per episode, two contrast categories with at least2 each). Functional coverage is0 verified cases; functional evaluation is unavailable, not0% accuracy and not success. The 20-candidate source pool still falls5 short of the earlier target25; excluding76 leaves19 eligible examples.

## Form clarification and tests

Project8 alone received additional explanatory headings. Machine control names, allowed values and selection modes are unchanged. Visually_identified and not_testable remain independent checkbox selections; functional_coverage is a separate single-choice control containing not_assessed. No XML dependency blocking that value was found. The reported browser interaction issue was not reproduced; browser behavior is not certified fixed. Ten reconciliation/form tests pass, including rejection of altered geometry, deleted draft, changed reviewer, missing task, earlier68 selection, automatic76 approval and unverified functional claim. The existing frozen v1.1 validator validates the authorized projection without modifying its source.

## Next stage

This checkpoint resolves the metadata QA blockers for screenshot-grounded evaluation. It is not a protocol-performance result or authorization to run inference. No inference, training, model download, pilot release or GPU/process modification occurred. Wait for explicit next-stage authorization. Previous diagnostic/adjudication/QA reports and the7/10 historical result are unchanged. A later interaction study needs exact-version evidence before any functional region may be added, in a new version.
