# Qwen3B native absolute-pixel development evaluation

Completed 10 generations on 10 independently reviewed development episodes. **Target hits: 0/10 (0%); strict coordinate/contract validity: 0/10; JSON syntax validity: 0/10.** Full pilot remains stopped pending manual inspection and a defensible reliability decision.

## Human review preservation
Project 7 tasks 58–67 each have one submitted annotation by reviewer ID 1, with creation/update timestamps; all ten were explicitly approved by the human reviewer. No drafts remained. Each approved annotation contains one finite, unrotated rectangle within the original 1080×2400 image. All instructions, source hashes and served image SHA256 values match the prepared package. Exact exported task/annotation records are preserved under private/; review_validation.json binds IDs, timestamps and hashes. Human decisions and boxes were not changed. Target percentages were converted to original pixels by their declared dimensions. Zero rejected/needs_context submissions were overridden.

## Frozen protocol and leakage controls
Model revision 66285546d2b821cf421d4f5eb2576359d3770cd3; all thirteen files reverified against the pinned receipt before model loading. Native point v1 parser and prompt hashes match the frozen preparation. Each original screenshot and exact current instruction were the only semantic inputs. Prompt dimensions came from processor metadata. Notes, target boxes, contrasts, source actions, goals, trees and other instructions were excluded from model_inputs.jsonl and model chat. The separate scoring process read ground_truth.evaluator_only.jsonl only after inference. No final-pilot labels or predictions were used.

Native AutoProcessor, Transformers 4.51.3/PyTorch 2.6.0+cu124, bf16, SDPA, greedy decoding, 128 maximum new tokens, seed 13. All images processed from 1080×2400 to 672×1484; grid [1,106,48]. Input tensor shapes and rendered prompt hashes were verified per example. The frozen conversion scales x by 1080/672 and y by 2400/1484; no unit guessing, repairs or clamping. Existing CPU evidence records 20 landmark conversions and eleven invalid-output rejections.

## Measured outcomes
| Task | Human contrast | Valid coordinates | Hit | Distance (original pixels) | Generation seconds |
|---|---|---|---|---|---|
| 58 | function | False | False | n/a | 5.21 |
| 59 | object | False | False | n/a | 0.91 |
| 60 | object | False | False | n/a | 0.95 |
| 61 | object | False | False | n/a | 0.97 |
| 62 | attribute | False | False | n/a | 0.92 |
| 63 | object | False | False | n/a | 0.96 |
| 64 | object | False | False | n/a | 0.95 |
| 65 | object | False | False | n/a | 0.95 |
| 66 | function | False | False | n/a | 0.96 |
| 67 | object | False | False | n/a | 1.00 |

Mean generation latency: 1.377s, CUDA-synchronized, excluding preprocessing/load. Peak allocated CUDA memory: 7.492 GiB. Per-example reserved/allocated peaks, raw text, grid, prompt and image hashes are in predictions.jsonl. Model load time is recorded separately in execution_receipt.json. Point-to-target distance is Euclidean distance to the closest target boundary (zero inside). Bounds are half-open for hit scoring; invalid results are misses and have undefined distance. This is a one-instruction-per-episode development diagnostic, not the paired 19-group evaluation. No pair metrics or generalization claims are warranted. Contrast coverage is limited to categories present in the human submissions; absent categories were not invented.

## Visual inspection and decision gate

All ten raw responses are Markdown-fenced JSON, rejected by the frozen literal-JSON contract. Thus the 0/10 all-example hit score reflects an output-format failure, not ten measured localization misses. Coordinate accuracy and point-to-target distance are undefined because no output passed parsing. Code fences were not removed and contained numbers were not promoted to predictions. The overlays show unchanged human targets and INVALID labels, with no model point or distance segment.

See grounding_overlays/overview.png and task-specific PNG/SVG overlays. Green rectangles are unchanged human targets; magenta crosses are scaled model points; dashed segments show shortest point-to-target distance. Original screenshots remain separate and hash-verified. Geometric misses alone do not establish an instruction-understanding failure; no target-description condition was run, so identification and localization cannot be separated from these outputs.

Manual human inspection of predictions is still required. This run does not automatically approve the interface. The frozen interface fails the all-output-valid gate and is not recommended for the full pilot. Investigate a dedicated GUI grounding model or separately reviewed structured-output interface, rather than repeatedly tuning this prompt; any changed parser would be a new protocol, not a retrospective success. Do not download additional weights or run the sealed full pilot/training without the next decision.

## Resources
One A100 (GPU0, UUID GPU-85ad0f3d-6017-50ba-720c-e4016c54ae3b) used under the user's exclusive research allocation and specific GPU0 authorization. No scheduler client was found; this records the user-authorized remote allocation, not a fabricated scheduler job. Exclusive local lock and no-existing-context check preceded execution. Persistent tmux ac_eval was used. Pancancer controller/workers retained their PID/start identities. No holder or genuine workload was stopped; restoration was unnecessary. GPU process/memory checks after exit are saved separately. No additional model or training ran.

Attach: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_eval`.
Log: `tail -f experiments/remote_a100/native-eval-20261114T112308Z/logs/run.log`.
