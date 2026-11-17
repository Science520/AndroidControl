# Data pipeline report

Observed: AMEX sample11 files/6,525,722 bytes and four Uni-GUI episode packages9,645,673 bytes were downloaded using exact immutable Hub revisions. Every payload passed expected size plus publisher LFS SHA256 or Git blob SHA1, and a local SHA256 was recorded. Source READMEs, attribution and all original action fields are retained. No archive-wide or full-dataset acquisition is claimed.

Adapters in scripts/adapters.py emit the requested common fields, with unknown hierarchy/app/split/next state as null or unassigned. AndroidControl reuses original canonical TFRecord/protobuf outputs and official split metadata. Source annotations and machine-generated trajectory provenance stay separate. An AMEX TASK_COMPLETE sentinel remains terminal; it is not converted into a click at(0,0). All source instruction spelling and repeated instructions are preserved.

The first unified_v1 checkpoint exposed that all remaining local AndroidControl records were test-only; it remains immutable. unified_v2 adds the bounded Uni-GUI sample. Existing source pixels/records are referenced with hashes; imported new pixels are immutable copies. Nothing is written back to old datasets.

Quality finding: Uni-GUI ExpenseAddMultipleFromGallery contains supplied steps0–12 and14–18. Step13 is missing in the publisher task file. next_screenshot is null at12 rather than manufacturing a12→14 transition. Complete acquisition means all files referenced by the selected source task JSON, not proof of a complete real-world trajectory. Another source episode ID says SystemBrightnessMaxVerify while its query concerns Wi-Fi security; both are preserved, and the mismatch remains a source-quality caveat.

Common split protection excludes prior pilot/dev episodes and their exact image hashes. Cross-split exact duplicates quarantine entire affected episodes. Source test records are excluded before embeddings, teacher prompts and graph construction. Near-duplicate heuristics are candidate discovery only, not a certification of leakage absence.

Manifests: datasets/amex_sample/<revision>/manifest.json, datasets/unigui_sample/<revision>/manifest.json, datasets/unified_v1/manifest.json, datasets/unified_v2/manifest.json. Read-only permissions plus SHA256 detect changes; they are not a WORM storage guarantee. Eleven automated ingestion/queue tests passed; final verification checks1,438 historical files and all existing annotation/task/draft/prediction rows unchanged.

