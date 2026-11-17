# Qwen3B native grounding diagnostic

**Result: preparation succeeded; development evaluation is blocked by missing independently reviewed real-screen targets. No accuracy or validity rate was measured. The native interface is not ready for the full pilot.**

## Evidence preservation
All 50 files from `grounding-diagnostic-20261114T091006Z` were copied and SHA256-verified into previous_diagnostic; originals were not changed. This preserves previous raw responses, prompts, screenshots, targets, processor details, metrics and logs. preservation_manifest.json records the hashes. Prior A/B/C results are historical synthetic diagnostics, not native-protocol results.

## Independent development inventory
Read-only SQLite inspection found six projects: original pilot (20 tasks/20 annotations), two synthetic demo projects (one each), source browsing (11 tasks/zero annotations), draft resolution (4/4), pilot self review (20/20). The registry maps the real reviewed pilot/reconciliation to existing pilot groups. No independently reviewed nonpilot real-screen set was found. The user-confirmed synthetic OPEN example is not an independent real-screen benchmark; synthetic SAVE is excluded.

Selected ten real source screenshots from ten distinct episodes deterministically by group ID, with one per episode, excluding all twenty pilot groups, their 16 episodes and duplicate clusters. No final evaluator labels or predictions were loaded. All ten screenshot hashes match source metadata. Source instructions are unchanged and source-observation/instruction hashes are recorded. These are **pending candidates**, not reviewed ground truth. Source app identity is unknown and contrast diversity remains unverified; human reviewers must assess coverage. Upstream original instructions do not substitute for this review.

The separate `human_review/` package contains Label Studio task import JSON, label config, screenshots, reviewer instructions and an HTML inspection index. No project, annotation or database was modified. Create a new project using the package, review each exact instruction and draw its target, then export submitted annotations with reviewer identity. Do not repeat Project 6 review. Do not derive targets from source actions or model output.

## Protocol and CPU results
See native_grounding_protocol.md and frozen_protocol.json. Native local processor/tokenizer loaded; actual preprocessing and chat inputs were checked for all ten screenshots. Each original 1080×2400 image becomes 672×1484; full per-example tensor shapes/grid and prompt hashes are preserved. Twenty synthetic landmark conversions across five original/processed dimension pairs passed; eleven invalid outputs were rejected. CUDA was not initialized and full model weights were not loaded by this run. The requested model revision is pinned; this run does not replace earlier upstream weight verification.

## Per-example human review table
| Example | Episode | Target review | Prediction |
|---|---|---|---|
| ac-0299abda112efe53265e33cb | 1018 | pending | not run |
| ac-10ccf5e92358f6c5607dbfb0 | 477 | pending | not run |
| ac-183f94e6059387a69c4f17e6 | 255 | pending | not run |
| ac-199a63e49dc33d80cf4e2876 | 557 | pending | not run |
| ac-19e11bc7396e132ff6fc5adb | 276 | pending | not run |
| ac-1b505a6af5ddea31bb2fdca4 | 858 | pending | not run |
| ac-1d1eaefb29c60a222185ca8a | 798 | pending | not run |
| ac-1e016ddb1faafacc7e1699ea | 738 | pending | not run |
| ac-2fc82dfffb380caafde0bc74 | 135 | pending | not run |
| ac-32ea906595089c450f877aee | 1058 | pending | not run |

predictions.jsonl is intentionally empty. metrics.json contains null performance/latency/memory fields and evaluated_examples=0. per_example_results.csv marks every example pending/not_run. grounding_overlays/ documents why overlays cannot yet be drawn: no reviewed targets and no predictions. Nothing is represented as a miss, success, or validated format without execution.

## Resources and execution
CPU work ran in persistent ac_eval window native_cpu with CUDA_VISIBLE_DEVICES empty and offline local model files. prepare.exit=0. GPU0/2 remained unoccupied at checks; GPU1/3 continued Pancancer. No process was signaled, no holder paused, no restoration required. Availability alone is not formal allocation; recheck allocation and process identity before a future one-GPU run. No extra models, full pilot or training were started.

Attach: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_eval`.
Log: `tail -f experiments/remote_a100/native-grounding-20261114T092631Z/logs/prepare.log` from the repository. The completed tmux window may have closed; logs and exit receipt persist.

## Next decision
Human review is the genuine gate. After validated independent submissions, execute the frozen native candidate on one allocated A100, record all raw responses/timing/peak memory, generate target/point overlays and inspect them manually. All output formats, image traceability, conversions and leakage checks must pass; a tiny development set cannot establish generalization. If native grounding remains unreliable, investigate a dedicated GUI grounding model rather than repeatedly tuning the prompt. Downloading another model still requires a separate authorized phase. No evidence yet supports full-pilot readiness.
