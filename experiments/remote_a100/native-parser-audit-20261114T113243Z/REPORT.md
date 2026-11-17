# Qwen native grounding parser audit

**V2 recovered 10/10 outputs; 7/10 valid predictions hit the frozen human targets (70%).** No inference was rerun. V1 historical strict validity remains 0/10 and its artifacts remain unchanged. Recovery changes serialization acceptance, not the model's locations.

## Evidence and input separation
Copied and SHA256-verified the complete previous run (76 files), including raw responses, prompt text/hashes, source images, original private task exports and frozen evaluator boxes. Original saved artifact manifest passed verification. Per-example prompts reconstruct exactly from the frozen template plus original instruction and processor dimensions. The user-added Label Studio explanations are evaluator-side metadata; they were **not model inputs**. No source action, tree, target coordinates or annotation explanation was inserted into model input. Original reviewer IDs/timestamps and annotations remain preserved; no Label Studio write or API mutation occurred.

## Declared Protocol v2
Version `native-processed-point-v2-fence-adapter-1`, parser SHA256 `c2d3567f499dde0fd1df88e5f6f138fa88b73ae09550536eee07193579a7b0ee`. Accept bare JSON or exactly one outer Markdown fence tagged lowercase `json`, using LF/CRLF delimiters and optional surrounding ASCII whitespace. Inner content must be one JSON object parsed with Python json, with duplicate-key and nonfinite-constant rejection. Exactly point_2d is permitted, containing two finite nonboolean numbers within recorded half-open processed-image bounds. No prose, second object, nested fence, arbitrary number extraction, unexpected field or coordinate repair is accepted. Four valid serialization tests, twenty-one invalid cases, and twelve synthetic coordinate conversions passed. Parser declaration/tests preceded target loading/scoring.

All ten saved responses use one recognized outer JSON fence. Removing that wrapper exposes valid strict point objects. All ten processed dimensions are 672×1484, reconstructed from grid [1,106,48] and patch size14; original dimensions are 1080×2400. Conversion remains x*1080/672, y*2400/1484 with independent axis factors. No coordinate units or ground-truth values changed.

## Results
| Measure | V1 historical | V2 retrospective audit |
|---|---:|---:|
| JSON-valid objects | 0/10 | 10/10 |
| Valid point outputs | 0/10 | 10/10 |
| Recovered predictions | — | 10 |
| Hit rate among valid outputs | undefined (zero valid) | 7/10 (70%) |
| Overall contract-scored hit rate | 0/10 | 7/10 |

| Task | Human contrast | Processed point | Original pixel point | Hit | Distance (px) |
|---|---|---|---|---|---|
| 58 | function | (305, 912) | (490.18, 1474.93) | False | 474.58 |
| 59 | object | (95, 530) | (152.68, 857.14) | True | 0.00 |
| 60 | object | (83, 1350) | (133.39, 2183.29) | True | 0.00 |
| 61 | object | (50, 130) | (80.36, 210.24) | False | 119.22 |
| 62 | attribute | (59, 603) | (94.82, 975.20) | False | 818.57 |
| 63 | object | (305, 400) | (490.18, 646.90) | True | 0.00 |
| 64 | object | (305, 139) | (490.18, 224.80) | True | 0.00 |
| 65 | object | (350, 590) | (562.50, 954.18) | True | 0.00 |
| 66 | function | (520, 130) | (835.71, 210.24) | True | 0.00 |
| 67 | object | (490, 885) | (787.50, 1431.27) | True | 0.00 |

Point-to-target distance uses the shortest Euclidean distance to the unchanged rectangle (zero inside). Hit uses half-open boxes, matching the previous scorer. Original human rectangles retain fractional pixels from the reviewed percentage geometry. No inferred target corrections or clamping were applied. Raw comparisons, parse decisions and original v1 status are in parser_audit.jsonl and raw_response_comparison.md; per_example_results.csv contains all outcomes. Mean valid-point distance: 141.237px.

## Decision
The universal v1 rejection was a serialization failure. After recovery, 3 genuine target misses remain, so serialization alone does not explain the grounding results. These are geometric failures against the human-approved boxes; they do not by themselves establish language-understanding failures. No separate target-description diagnostic was run.

V2 is a separately declared, hash-pinned parser candidate, not a retroactive modification of v1. It merits fresh independent development validation of the unchanged inference prompt plus this adapter, but 70% on these ten already-observed examples is not sufficient evidence to release the sealed pilot. Do not tune repeatedly on these examples. Inspect the overlays and remaining misses; investigate a dedicated GUI grounding model if reliability remains inadequate. Constrained decoding is not required to recover these ten outputs, whose inner objects are valid, but may be considered as a separately validated future interface for malformed outputs. No new model was downloaded.

This retrospective, ten-episode development audit establishes neither statistical generalization nor improvement in model localization. Prompt, weights and generated coordinates are unchanged. No full-pilot run or training occurred. No GPU/CUDA use or process signals were needed; Pancancer and holder services were untouched.

## Overlay inspection

The ten-panel overlay was visually inspected against the recorded image/task identities and numeric scores. Task 58 lands in the blank heading row to the left of the human-selected right-chevron control (474.58px from its rectangle). Task 61 lands above the human-selected in-panel icon, near the background top toolbar (119.22px). Task 62 lands at the Easy text label while the reviewed rectangle encloses the checkbox at the right (818.57px). These observations describe visible positions, not proven causes or alternative acceptable targets. Whether tapping text or background would activate a control was not tested and does not change the frozen box-based scoring. The other seven points lie within their reviewed rectangles. No human target was corrected based on a model output.

Assistant overlay inspection is recorded here; independent user inspection and fresh development validation remain outstanding.
