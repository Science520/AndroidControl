# Development evidence and model readiness

The paired v8 study of Qwen2.5-VL-3B is complete. Twenty continuations from v7 and thirty from v8 make fifty policies on Q. The eight v9 seeds are fresh. This comparison prospectively tests the contrast to Sham and separates spacing and order.

The archived gates require at least 95% validity, agreement of 95/200 without logs and 219/400 with complete logs, and at least 30% click agreement separately for each requested type field. The following figures pool the two requests for readability. The decisions use each separately. See development9.csv and gates9.py.

| Model and run | Complete agreement | Click agreement | Prior threshold |
|---|---:|---:|---|
| UI-TARS-1.5-7B, v5 mixed batch GPU 3 | 494/800 | 344/580 | Passed |
| Qwen3.5-9B, one v5 fit | 571/800 | 425/580 | Passed |
| Gemma 3 4B IT, calibrated | 242/800 | 113/580 | Failed |
| SmolVLM2 413 | 175/800 | 62/580 | Failed |
| SmolVLM2 414 | 174/800 | 73/580 | Failed |

Seed 414 returned valid actions on all 800 trials. Of 580 click references, 150 did not receive a click and 357 received an inaccurate click. The remaining 101 agreements on 220 non-click references are also imperfect. The old resize changed aspect ratios on 199 of 200 development inputs. A new letterbox utility passed coordinate round trips and synthetic processor checks with 243 visual tokens. It requires matching coordinate transforms and evaluation in the original frame. No causal improvement has been measured. Stage 1 uses the old processor with the old pilots for comparability. Neither pilot has the two corruptions required by the proposed field gate.

## Direct acquisition

The [GLM config](https://huggingface.co/zai-org/GLM-4.1V-9B-Thinking/blob/main/config.json) uses glm4v. Its ModelScope release identifies GLM-4-9B-0414 and MIT. The [Gemma 4 config](https://huggingface.co/google/gemma-4-E4B-it/blob/main/config.json) uses gemma4. Its release identifies Google Gemma 4 and Apache 2.0. Per-file source revisions, byte counts and SHA-256 checksums are pinned in assets9.json. Direct HTTPS to ModelScope completed with every recorded digest verified. No remote model code was executed. No optional model was obtained.

GLM loads its config, tokenizer and processor under Transformers 5.4.0. The meta model has 80 language query/value projections. A 360 by 720 synthetic frame consumed 338 visual tokens. The stop IDs are 151329, 151336, 151338 and 151348. Switching enable_thinking did not change the local template. A bare JSON training target does not guarantee suppressed reasoning. Preserve and score any reasoning in full.

Gemma 4 is absent from the 5.4.0 config map. An isolated local overlay of Transformers 5.6.2 loaded its config, tokenizer, processor and meta architecture. The wheel digest is f8d3a1bb96778fed9b8aabfd0dd6e19843e4b0f2bb6b59f32b8a92051b0f348f. The analogous synthetic check gave 253 visual tokens, 66 language query/value projections and stop IDs 1, 106 and 50. The thinking switch changed this template. These checks leave actual training and the two development gates untested.

UI-TARS uses the Qwen2.5-VL architecture and cannot provide independent decoder evidence. The v5 pilot is recorded in acl5_qfit3_1_3.gate.json. Qwen3.5-9B is a fallback only. All v9 family claims require separate checks.
