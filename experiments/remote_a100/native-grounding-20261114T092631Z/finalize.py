from pathlib import Path
import json,hashlib,datetime,html,subprocess
R=Path(__file__).resolve().parent; ROOT=Path.cwd()
def sha(p): return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def save(p,x): p.write_text(json.dumps(x,indent=2)+'\n')
assert (R/'prepare.exit').read_text().strip()=='0'
m=json.loads((R/'development_dataset_manifest.json').read_text()); c=json.loads((R/'frozen_protocol.json').read_text()); v=json.loads((R/'cpu_validation.json').read_text())
assert c['parser_sha256']==sha(R/'native_protocol.py') and c['prompt_template_sha256']==sha(R/'prompt_template.txt')
page=['<!doctype html><meta charset="utf-8"><title>Pending independent development review</title><style>body{font-family:sans-serif;max-width:1000px;margin:auto}article{border-top:1px solid #aaa;padding:1em}img{max-width:360px}strong{color:#9a4200}</style><h1>Ten pending development candidates</h1><p>Original screenshots and source instructions only. No targets or predictions are supplied. These are not approved evaluation examples. Use the separate Label Studio import package to submit decisions and rectangles.</p>']
for x in m['examples']:
    page.append(f'<article><h2>{html.escape(x["example_id"])}</h2><p>Episode {html.escape(x["episode_id"])} · <strong>Pending human review</strong></p><p>{html.escape(x["instruction"])}</p><img src="screenshots/{x["example_id"]}.png" alt="Original screenshot"><p>SHA256: {x["image_sha256"]}</p></article>')
(R/'human_review/index.html').write_text('\n'.join(page))
(R/'native_grounding_protocol.md').write_text(f'''# Native absolute-pixel grounding protocol v1

Status: frozen candidate, CPU validated; no model generations or human-inspected development outcomes yet. This does not validate a Qwen GUI interface.

## Evidence and scope
The [official Qwen2.5-VL release](https://qwenlm.github.io/blog/qwen2.5-vl/) describes point/bounding-box localization and structured JSON. The [upstream coordinate clarification](https://github.com/QwenLM/Qwen3-VL/issues/830) identifies absolute coordinates in the resized image. [Transformers 4.51.3 documentation](https://huggingface.co/docs/transformers/v4.51.3/en/model_doc/qwen2_5_vl) covers the native model and processor. These support trying absolute coordinates; they do not guarantee this exact `point_2d` schema or reliable 3B GUI grounding. No prior normalized outputs have been reinterpreted.

The inspected installed `image_processing_qwen2_vl.py` is copied beside this report. Its resize path rescales the full image with smart_resize; it does not crop. Patch size is 14, merge size 2, temporal patch size 2. Dimensions are rounded to multiples of 28 within pixel limits. `image_grid_thw=[t,h,w]` gives processed width `w*14` and height `h*14`, before spatial merging. No EXIF transform, extra crop or external resize is applied. The original RGB screenshot goes directly through the native processor, once.

## Input and parsing
One original screenshot and one exact current instruction. Image dimensions in the fixed prompt are processor metadata, not target information. No goal, action, accessibility tree, boxes, points, A/B labels or sibling instructions enter the chat.

Strict output: `{{"point_2d":[x,y]}}`. Both values are finite JSON numbers (not booleans); integer or subpixel values are allowed. Origin is top left, x rightward and y downward. Require `0 <= x < processed_width` and `0 <= y < processed_height`. JSON must have exactly this one key; duplicate keys, prose, markdown, trailing punctuation and extra fields fail. No repair, clamping, inferred units or normalized fallback. Small numeric values remain literal pixels; units cannot be inferred from magnitude.

Original continuous pixel location: `x_original = x * original_width / processed_width`, `y_original = y * original_height / processed_height`. Separate axis scales account for rounding. No integer rounding or half-pixel offset is applied. Targets remain in original image coordinates. After human review, score original points against unchanged half-open target rectangles; report Euclidean distance to the nearest rectangle boundary (zero for interior points). Target overlap and boundary conventions must be recorded before predictions. JSON validity and coordinate validity are separate, and invalid outputs count as misses in the all-example hit rate.

## Frozen configuration
- Model revision: `{c['model_revision']}`.
- Parser: `{c['protocol_version']}`, SHA256 `{c['parser_sha256']}`.
- Prompt template SHA256: `{c['prompt_template_sha256']}`.
- Processor config SHA256: `{sha(R/'processor_configuration.json')}`.
- Transformers {c['transformers_version']}; PyTorch {c['torch_version']}.
- Native AutoProcessor, use_fast=false, local_files_only=true, trust_remote_code=false.
- min_pixels=200704; max_pixels=1003520; bf16/SDPA intended for GPU execution.
- Greedy generation, do_sample=false, num_beams=1, max_new_tokens=128, seed=13.
- Rendered per-example prompts and hashes, original/processed dimensions and all input tensor shapes are saved in the dataset manifest and human_review directory.

All ten candidate images are 1080×2400 and process to 672×1484, grid [1,106,48]. Synthetic transformation checks also exercise unchanged, enlarged, landscape and rounded dimensions. Twenty analytic landmarks pass round-trip checks; eleven malformed/out-of-range cases are rejected. This validates coordinate arithmetic and preprocessing, not model accuracy.

Any prompt/parser change requires a new version and a new run directory. Do not tune on the sealed pilot. Review completion, independent-label validation, explicit GPU allocation, raw generation capture, target scoring and human overlay inspection remain required before recommending full-pilot execution. No GPU runner was launched for this unreviewed package.
''')
rows='\n'.join(f'| {x["example_id"]} | {x["episode_id"]} | pending | not run |' for x in m['examples'])
(R/'qwen3b_native_grounding_report.md').write_text(f'''# Qwen3B native grounding diagnostic

**Result: preparation succeeded; development evaluation is blocked by missing independently reviewed real-screen targets. No accuracy or validity rate was measured. The native interface is not ready for the full pilot.**

## Evidence preservation
All 50 files from `grounding-diagnostic-20261114T091006Z` were copied and SHA256-verified into previous_diagnostic; originals were not changed. This preserves previous raw responses, prompts, screenshots, targets, processor details, metrics and logs. preservation_manifest.json records the hashes. Prior A/B/C results are historical synthetic diagnostics, not native-protocol results.

## Independent development inventory
Read-only SQLite inspection found six projects: original pilot (20 tasks/20 annotations), two synthetic demo projects (one each), source browsing (11 tasks/zero annotations), draft resolution (4/4), pilot self review (20/20). The registry maps the real reviewed pilot/reconciliation to existing pilot groups. No independently reviewed nonpilot real-screen set was found. The user-confirmed synthetic OPEN example is not an independent real-screen benchmark; synthetic SAVE is excluded.

Selected ten real source screenshots from ten distinct episodes deterministically by group ID, with one per episode, excluding all twenty pilot groups, their {m['excluded_pilot_episodes']} episodes and duplicate clusters. No final evaluator labels or predictions were loaded. All ten screenshot hashes match source metadata. Source instructions are unchanged and source-observation/instruction hashes are recorded. These are **pending candidates**, not reviewed ground truth. Source app identity is unknown and contrast diversity remains unverified; human reviewers must assess coverage. Upstream original instructions do not substitute for this review.

The separate `human_review/` package contains Label Studio task import JSON, label config, screenshots, reviewer instructions and an HTML inspection index. No project, annotation or database was modified. Create a new project using the package, review each exact instruction and draw its target, then export submitted annotations with reviewer identity. Do not repeat Project 6 review. Do not derive targets from source actions or model output.

## Protocol and CPU results
See native_grounding_protocol.md and frozen_protocol.json. Native local processor/tokenizer loaded; actual preprocessing and chat inputs were checked for all ten screenshots. Each original 1080×2400 image becomes 672×1484; full per-example tensor shapes/grid and prompt hashes are preserved. Twenty synthetic landmark conversions across five original/processed dimension pairs passed; eleven invalid outputs were rejected. CUDA was not initialized and full model weights were not loaded by this run. The requested model revision is pinned; this run does not replace earlier upstream weight verification.

## Per-example human review table
| Example | Episode | Target review | Prediction |
|---|---|---|---|
{rows}

predictions.jsonl is intentionally empty. metrics.json contains null performance/latency/memory fields and evaluated_examples=0. per_example_results.csv marks every example pending/not_run. grounding_overlays/ documents why overlays cannot yet be drawn: no reviewed targets and no predictions. Nothing is represented as a miss, success, or validated format without execution.

## Resources and execution
CPU work ran in persistent ac_eval window native_cpu with CUDA_VISIBLE_DEVICES empty and offline local model files. prepare.exit=0. GPU0/2 remained unoccupied at checks; GPU1/3 continued Pancancer. No process was signaled, no holder paused, no restoration required. Availability alone is not formal allocation; recheck allocation and process identity before a future one-GPU run. No extra models, full pilot or training were started.

Attach: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_eval`.
Log: `tail -f {R.relative_to(ROOT)}/logs/prepare.log` from the repository. The completed tmux window may have closed; logs and exit receipt persist.

## Next decision
Human review is the genuine gate. After validated independent submissions, execute the frozen native candidate on one allocated A100, record all raw responses/timing/peak memory, generate target/point overlays and inspect them manually. All output formats, image traceability, conversions and leakage checks must pass; a tiny development set cannot establish generalization. If native grounding remains unreliable, investigate a dedicated GUI grounding model rather than repeatedly tuning the prompt. Downloading another model still requires a separate authorized phase. No evidence yet supports full-pilot readiness.
''')
# Record actual process identities, not environments/secrets.
with (R/'pancancer_processes_after.txt').open('w') as f: subprocess.run(['ps','-p','35890,36028,36029','-o','pid,lstart,stat,comm'],stdout=f,check=True)
with (ROOT/'PROJECT.md').open('a') as f: f.write(f'\n## {datetime.datetime.now(datetime.timezone.utc).isoformat()} — native absolute-pixel candidate prepared\n- {R.relative_to(ROOT)}: preserved 50 prior diagnostic files with hashes; froze native point prompt/parser and inspected native processor. CPU checks passed for ten real nonpilot candidates, 20 synthetic landmarks and 11 invalid-output cases.\n- No independent reviewed real-screen development set exists in current review inventory; separate ten-episode human-review import package prepared without targets or auto-approvals. All pilot episodes/duplicate clusters excluded; final labels not used.\n- Native GPU evaluation and full pilot not run; empty predictions/null metrics explicitly recorded. Pancancer untouched, no CUDA initialization, holder changes, additional models or training.\n')
print('Reports, human review index and PROJECT.md entry written',flush=True)
