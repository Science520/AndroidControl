# Qwen 3B grounding diagnostic

Run `grounding-diagnostic-20261114T091006Z`; model revision `66285546d2b821cf421d4f5eb2576359d3770cd3`. **No tested protocol is validated for the full pilot.** Six generations were completed on the existing single synthetic screen. This is a failure diagnosis, not a benchmark or statistically supported comparison. The 19 final evaluation groups were never used for prompt tuning or inference.

## 1. Original failure and preservation

The previous OPEN response was `{"state":"click","x":0.49875,"y":0.326388}`. On 560×840 it maps to (279.3,274.16592). The unchanged OPEN target is [30,150,250,300]. The point is **29.3 pixels right of the target**, on white background (RGB255,255,255), not on SAVE or an adjacent control. Original failed response/logs, image, target file, exact prompt, processor configuration, hashes and adapter are copied under preserved/; hashes verified after the diagnostic. Original run was not overwritten.

![Original image and separate failure overlay](original_failure_overlay.png)

The OPEN button is visually clear and uniquely labeled. Its drawing matches the target, with a minor convention detail: Pillow's rectangle includes the final pixel at x250/y300 while evaluator geometry uses half-open right/bottom edges. This one-pixel difference cannot account for a 29.3px error and was not changed. Prior grid [1,60,40] with patch14 yields processed height840/width560; original size is identical. No crop or resize mismatch explains this failure.

## 2. Official grounding conventions and implementation

The [Qwen release documentation](https://qwenlm.github.io/blog/qwen2.5-vl/) describes both point and box grounding with JSON, trained using actual image-scale coordinates rather than traditional normalization. The [upstream Qwen discussion](https://github.com/QwenLM/Qwen3-VL/issues/830) clarifies that absolute coordinates refer to the resized image. This supports a native absolute-coordinate interface; it does not establish reliable direct [0,1] output on this 3B checkpoint. Normalized instruction-following is not prohibited, but must be validated empirically.

Installed Transformers4.51.3 code was inspected and copied with hashes: inspected_image_processing_qwen2_vl.py and inspected_modeling_qwen2_5_vl.py. smart_resize rounds dimensions to patch_size×merge_size=28 multiples within min/max pixel bounds, preserving aspect ratio approximately; this image remains560×840. image_grid_thw stores temporal/height/width patch counts; multiply spatial counts by patch_size14 to recover processed dimensions. The installed image preprocessing path resizes/rescales/normalizes and patches; no crop is applied here. Conditional generation emits coordinate strings through lm_head; there is no deterministic geometric guarantee on those text tokens.

For an explicitly declared native absolute-pixel protocol, transform `x_original=x_processed×W_original/W_processed` and likewise for y. Do not apply this transformation to outputs requested as normalized. The conversion unit test passed on differing original/processed sizes. Native absolute generation was **not** run in this comparison, and the old failed response was not reinterpreted. See [version-specific implementation documentation](https://huggingface.co/docs/transformers/v4.51.3/en/model_doc/qwen2_5_vl) and official_findings.json.

## 3. Frozen diagnostic conditions

A reuses the exact previous direct normalized point prompt. B asks for a normalized [left,top,right,bottom] target box. C asks for a short visible target description and normalized point in the same response. Each has its own prompt/hash in frozen_diagnostic_config.json. The coordinate convention in **all three tested conditions is [0,1] relative to full image width/height**, per requested schemas. B center hit and box IoU are distinct diagnostic measures; a box is never silently substituted for the pilot click output. All examples and conditions were fixed before generation; none were selected based on predictions. One fresh message per instruction/condition; no conversational carryover or ground-truth input.

Strict parsing rejects trailing punctuation, duplicate keys, unsupported fields, malformed escaping, nonfinite/Boolean/out-of-range coordinates and degenerate/reversed boxes. No output was trimmed, repaired, clamped or reinterpreted. Sixteen parser/conversion tests passed. Model and processor match the previous environment, BF16/SDPA, greedy128-token limit, seed13, native processor min/max pixels200704/1003520. All six visual tensors have image_grid [1,60,40], pixel_values[2400,1176], processed560×840. Actual text shapes, prompts and latencies are recorded per response.

## 4. Development results and limitations

Available data: **one synthetic screen**, two dependent instructions. The user explicitly confirmed OPEN's target in the task. SAVE is a pre-existing generated fixture without an independent human-review receipt. No separate set of approximately10 independently reviewed examples was found; additional development annotations were requested. Do not call the two instructions independent samples or calculate a bootstrap interval from them.

| Protocol | Valid outputs | Invalid rate (2 fixtures) | User-confirmed OPEN | Descriptive point/center hits (2 fixtures) |
|---|---:|---:|---|---:|
| A | 2/2 | 0% | miss/invalid | 0/2 |
| B | 1/2 | 50% | miss/invalid | 1/2 |
| C | 0/2 | 100% | miss/invalid | 0/2 |

| Protocol | Target | Original-pixel point / box center | Outcome | Distance to target (px) | Box IoU |
|---|---|---|---|---:|---:|
| A | OPEN | [279.3, 274.16592] | miss | 29.30000000000001 | N/A |
| A | SAVE | [280.0, 700.0] | miss | 50.0 | N/A |
| B | OPEN | N/A (invalid) | invalid | N/A | N/A |
| B | SAVE | [436.80000000000007, 592.2] | hit | 0.0 | 0.4704 |
| C | OPEN | N/A (invalid) | invalid | N/A | N/A |
| C | SAVE | N/A (invalid) | invalid | N/A | N/A |

Distances are Euclidean point-to-rectangle distances, zero inside; invalid outputs have no spatial score rather than repaired coordinates. B/SAVE center hits, but IoU is0.4704, below a descriptive0.5 threshold: a center hit does not mean tight full-button localization. Outcomes from this single screen do not establish comparative reliability.

![Three protocol diagnostic comparison](protocol_comparison.png)

## 5. Error analysis

A/OPEN exactly reproduces the prior failure. A/SAVE also misses: its point is below-left of the SAVE button, on whitespace. No resize/crop discrepancy explains either. B/OPEN appends a period after its JSON object and is invalid. C outputs add trailing periods and malformed escaped label quotes, so both are invalid. Human inspection of raw C text sees descriptions naming the visible blue OPEN and green SAVE buttons, but these words can also echo the instruction. They are not proof of correct visual identification, and no numeric localization score is extracted from invalid responses. Target identification, serialization and location prediction remain separate possible failure stages. None of these errors proves a language-understanding failure.

Raw outputs, unmodified:

**A / OPEN**
```text
{"state":"click","x":0.49875,"y":0.326388}
```

**A / SAVE**
```text
{"state":"click","x":0.5,"y":0.8333333333333334}
```

**B / OPEN**
```text
{"state":"target","box":[0.13,0.26,0.43,0.47]}.
```

**B / SAVE**
```text
{"state":"target","box":[0.67, 0.63, 0.89, 0.78]}
```

**C / OPEN**
```text
{"target_description":"the blue button labeled \"OPEN\"","state":"click","x":0.5,"y":0.36}.
```

**C / SAVE**
```text
{"target_description":"the green button labeled \"SAVE\"","state":"click","x":0.5,"y":0.5}.
```

## 6. Recommended interface and decision

**Do not promote A, B or C to a validated frozen pilot interface.** Their prompt hashes are frozen for reproducibility of this diagnostic only. B's single SAVE center hit is insufficient to select it, especially with OPEN invalid and IoU below0.5. C did not solve strict serialization. No normalized-protocol improvement is established.

The evidence-supported next candidate is native absolute point output such as a single `{"point_2d":[x,y]}` in processed-image pixels, with strict bounds and deterministic processed-to-original conversion. This is a proposed new predeclared condition, **not an executed or validated adapter**. Keep its prompt/parser fixed before testing approximately10 separately reviewed development examples from diverse screens/episodes and target types; do not tune on final pilot groups. Such validation must include original-versus-processed dimensions and absence of target metadata in model input. If strict JSON remains unreliable, evaluate a separately declared serialization protocol rather than silently repairing responses.

Qwen3B is operationally capable of loading/generation, but **not yet ready for the full19-group evaluation under a defensible frozen grounding protocol**. No full pilot, training or other model download occurred.

## 7. Resource preservation and artifacts

GPU0 was rechecked empty and used under the user's diagnostic authorization. GPU2 was also inspected, but not used. Restored pancancer controller and worker PID/start-time identities remained unchanged before/after. No signals, job restart, holder pause or holder restoration occurred. The model process exited; final NVML process listing contains only the genuine jobs on GPUs1/3. GPU0 memory returned to0MiB; transient utilization in the exit sample may reflect the just-finished kernel window.

Load time 9.171s; peak allocated 8,131,575,808 bytes; exact per-response latency is in predictions.jsonl. Execution ran in ac_eval with logs/diagnostic.log and diagnostic.exit=0. Exit0 means the diagnostic completed, not that model grounding passed. Preservation/report/figure/source hashes are in artifact_manifest.json.

Attach: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_eval`. Log: `tail -n80 /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/grounding-diagnostic-20261114T091006Z/logs/diagnostic.log`.
