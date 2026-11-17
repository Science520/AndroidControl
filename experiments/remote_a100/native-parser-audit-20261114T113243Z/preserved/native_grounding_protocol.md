# Native absolute-pixel grounding protocol v1

Status: frozen candidate, CPU validated; no model generations or human-inspected development outcomes yet. This does not validate a Qwen GUI interface.

## Evidence and scope
The [official Qwen2.5-VL release](https://qwenlm.github.io/blog/qwen2.5-vl/) describes point/bounding-box localization and structured JSON. The [upstream coordinate clarification](https://github.com/QwenLM/Qwen3-VL/issues/830) identifies absolute coordinates in the resized image. [Transformers 4.51.3 documentation](https://huggingface.co/docs/transformers/v4.51.3/en/model_doc/qwen2_5_vl) covers the native model and processor. These support trying absolute coordinates; they do not guarantee this exact `point_2d` schema or reliable 3B GUI grounding. No prior normalized outputs have been reinterpreted.

The inspected installed `image_processing_qwen2_vl.py` is copied beside this report. Its resize path rescales the full image with smart_resize; it does not crop. Patch size is 14, merge size 2, temporal patch size 2. Dimensions are rounded to multiples of 28 within pixel limits. `image_grid_thw=[t,h,w]` gives processed width `w*14` and height `h*14`, before spatial merging. No EXIF transform, extra crop or external resize is applied. The original RGB screenshot goes directly through the native processor, once.

## Input and parsing
One original screenshot and one exact current instruction. Image dimensions in the fixed prompt are processor metadata, not target information. No goal, action, accessibility tree, boxes, points, A/B labels or sibling instructions enter the chat.

Strict output: `{"point_2d":[x,y]}`. Both values are finite JSON numbers (not booleans); integer or subpixel values are allowed. Origin is top left, x rightward and y downward. Require `0 <= x < processed_width` and `0 <= y < processed_height`. JSON must have exactly this one key; duplicate keys, prose, markdown, trailing punctuation and extra fields fail. No repair, clamping, inferred units or normalized fallback. Small numeric values remain literal pixels; units cannot be inferred from magnitude.

Original continuous pixel location: `x_original = x * original_width / processed_width`, `y_original = y * original_height / processed_height`. Separate axis scales account for rounding. No integer rounding or half-pixel offset is applied. Targets remain in original image coordinates. After human review, score original points against unchanged half-open target rectangles; report Euclidean distance to the nearest rectangle boundary (zero for interior points). Target overlap and boundary conventions must be recorded before predictions. JSON validity and coordinate validity are separate, and invalid outputs count as misses in the all-example hit rate.

## Frozen configuration
- Model revision: `66285546d2b821cf421d4f5eb2576359d3770cd3`.
- Parser: `native-processed-point-v1`, SHA256 `8adffadf9a71ce805151329ced8c2a0db40a2b27c5912bf364ad7ae6a0bf5915`.
- Prompt template SHA256: `5b752130ccfb276aff29a759b2290f37dd78ea04caf9d49fb81b47c2db581cd3`.
- Processor config SHA256: `538be135968011191923a1b524ba776c532a2a7a92f2d92b8c6d83e1d8b07de6`.
- Transformers 4.51.3; PyTorch 2.6.0+cu124.
- Native AutoProcessor, use_fast=false, local_files_only=true, trust_remote_code=false.
- min_pixels=200704; max_pixels=1003520; bf16/SDPA intended for GPU execution.
- Greedy generation, do_sample=false, num_beams=1, max_new_tokens=128, seed=13.
- Rendered per-example prompts and hashes, original/processed dimensions and all input tensor shapes are saved in the dataset manifest and human_review directory.

All ten candidate images are 1080×2400 and process to 672×1484, grid [1,106,48]. Synthetic transformation checks also exercise unchanged, enlarged, landscape and rounded dimensions. Twenty analytic landmarks pass round-trip checks; eleven malformed/out-of-range cases are rejected. This validates coordinate arithmetic and preprocessing, not model accuracy.

Any prompt/parser change requires a new version and a new run directory. Do not tune on the sealed pilot. Review completion, independent-label validation, explicit GPU allocation, raw generation capture, target scoring and human overlay inspection remain required before recommending full-pilot execution. No GPU runner was launched for this unreviewed package.
