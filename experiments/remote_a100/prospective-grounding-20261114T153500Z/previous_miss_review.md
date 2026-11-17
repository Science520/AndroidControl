# Previous misses — source-only evidence review

Purpose: separate visible identity from independently demonstrated behavior. This package adds no annotations or metric changes. The old ten remain 10/10 valid, 7/10 exact-box hits. It is separate from the fresh prospective Label Studio tasks. No model outputs or model-coordinate overlays are included in previous_misses/. Original approved rectangles are retained as historical visual annotations, not evidence of where clicking works.

## Task 58 — Similar Products

Instruction: `click on similar product`. [Original screenshot](previous_misses/task-58.png). The old approved rectangle encloses the right chevron. The verified source tree identifies clickable ViewGroup 176, window 192, bounds [0,1404,1080,1551], with Similar Products text child 302 and chevron ImageView 303. Children are not independently marked clickable. [Source tree](previous_misses/task-58-tree.json).

The source tap (518,1477) is in the row's blank area, and the [next captured screenshot](previous_misses/task-58-next-screenshot.png) shows a Similar Products listing. [Recorded sequence](previous_misses/task58_source_sequence.json). This preserves strong evidence of row activation at the demonstrated point. It is **not execution of the model coordinate**, and neither one nearby tap nor a clickable accessibility parent proves every pixel of the row. No full functional rectangle is certified in this package. Classification: clickable_region_ambiguity; exact model-coordinate outcome unresolved. A version-linked hit-test mapping or systematic exact-state replay is needed for any newly verified row region.

## Task 61 — foreground More versus background toolbar

Instruction: `Click on the more icon at the top left corner of the screen.` [Original screenshot](previous_misses/task-61.png). The historical target is the circular horizontal ellipsis on the upper left of the foreground Morning Yoga panel. The square-outline icon with red badge in the dimmed toolbar above is a **different control**. Do not merge their regions or use the generic accessibility ancestor as one acceptable control. Source tap (71,372) agrees with the foreground icon. [Source tree](previous_misses/task-61-tree.json) is coarse and does not establish background tap behavior. Classification: spatial_localization_error with plausible target_identification_error; internal model cause not established. Exact effect at the background position is not tested here.

## Task 62 — Easy label versus checkbox

Instruction: `Select the Difficulty level as Easy`. [Original screenshot](previous_misses/task-62.png). Window 600 node 58 is a clickable Easy row, bounds [42,899,1038,1026], with text child 71 (Easy), separately clickable info child 72, and checkbox child 73. [Source tree](previous_misses/task-62-tree.json). Label and checkbox share a parent, but shared hierarchy does not prove identical handlers or tap effects. The separate info action demonstrates why children cannot be treated as interchangeable by default.

The recorded source tap (966,976) hits the checkbox; the [next screenshot](previous_misses/task-62-next-screenshot.png) shows Easy checked and 196 trails. [Source sequence](previous_misses/task62_source_sequence.json). It proves the captured checkbox tap effect, not an Easy-label tap. No matching APK/version/state replay or version-linked handler evidence was obtained in this preparation. **Label-tap outcome remains unresolved; region_status for the uncertain label action is ambiguous/not_testable, not interaction_verified.** No functional label box is created; no expansion of the old target.

For resolution, preserve exact capture and app version/build, restore identical unchecked state, test label and checkbox separately, record actual tap coordinates and before/after checkbox/filter state with video/tree/screenshot hashes, and justify the extent of any region independently of model outputs. A current app version with different UI is insufficient. This stage does not install or run an app.

## Evidence provenance

Source-only historical rectangles/annotation IDs and exact instructions are in [source_only_cases.json](previous_misses/source_only_cases.json). Trees, observation records and recorded next states are byte-for-byte copies of the prior adjudication evidence. Historical/source hashes and the new artifact manifest preserve lineage. No new human approval is asserted. Functional regions remain empty until independently supported and reviewed; the existing historical report remains immutable.
