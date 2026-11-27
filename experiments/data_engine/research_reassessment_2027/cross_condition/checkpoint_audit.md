# Checkpoint audit

Run on 26 November 2026 on CPU, before any inference (`audit_phase0.py` → `audit_phase0.json`). **All prerequisites pass.**

## Checkpoints

All paths are relative to `experiments/data_engine/research_reassessment_2027/`. The final checkpoint of each run is `lora/runs/<name>/checkpoint-02000/`.

| Checkpoint | Trained on | Seed | Adapter sha256 (first 12) | Config sha256 (first 12) | Data-order hash | Training script | Stored validation step accuracy | Invalid outputs |
|---|---|---|---|---|---|---|---|---|
| `screen_seed20261125` | screenshot | 20261125 | `a236b6b95877` | `0de54f2422e3` | `4cda8690` | `5b22254e` | 32.03 | 0 |
| `screen_seed20261126` | screenshot | 20261126 | `aea10cc20ba9` | `3c4955c0955f` | `2dbf54e4` | `c0c4cdde` | 31.30 | 0 |
| `screen_seed20261127` | screenshot | 20261127 | `5be03d9885aa` | `7f629481b811` | `17329ff9` | `c0c4cdde` | 31.74 | 0 |
| `goal_history_seed20261125` | goal + history | 20261125 | `a6a5d35484b7` | `b118b86d333f` | `4cda8690` | `5b22254e` | 62.61 | 1 |
| `goal_history_seed20261126` | goal + history | 20261126 | `175164971930` | `157feee6c8c9` | `2dbf54e4` | `c0c4cdde` | 62.32 | 0 |
| `goal_history_seed20261127` | goal + history | 20261127 | `239b1f35f07a` | `3fa6efb688fe` | `17329ff9` | `c0c4cdde` | 61.59 | 0 |
| `step_seed20261125` | step instruction | 20261125 | `9a73d777c2fb` | `c3817be61a87` | `4cda8690` | `5b22254e` | 85.07 | 0 |
| `step_seed20261126` | step instruction | 20261126 | `786da08413d4` | `96761eabbf0e` | `2dbf54e4` | `c0c4cdde` | 85.94 | 0 |
| `step_seed20261127` | step instruction | 20261127 | `791f05ccd6d6` | `b99605347c92` | `17329ff9` | `c0c4cdde` | 85.22 | 0 |

Checks:

- **Complete:** each directory holds `adapter_model.safetensors` (7,391,728 bytes), `adapter_config.json`, `state.pt`, `manifest.json`; every file matches the hash in its manifest; every manifest says step 2000; every run's `result.json` says completed with 2,000 updates.
- **Three seeds per condition:** yes. The nine adapters are nine distinct files.
- **Same base model:** revision `66285546d2b821cf421d4f5eb2576359d3770cd3` in all nine configs; all 13 base-model files match the registry hashes; every adapter config points at that revision, with r 8, alpha 16, `q_proj` + `v_proj`.
- **Same data, prompt and pixels:** one data-manifest hash, one system-prompt hash, the same pixel limits (64 × 28 × 28 to 448 × 28 × 28) in all nine.
- **Same data order within a seed:** the three conditions of a seed share a schedule hash.
- **No test use:** `final_test_used` and `test_evaluation` are false in all nine.

One thing to know: seed 1 was trained with script version `5b22254e`, seeds 2–3 with `c0c4cdde`. The only difference is one added prompt branch for the goal-only diagnostic. Prompt construction for the three main conditions, the parser and the scorer are byte-identical between the two versions (diffed).

## Prompt templates used in training

System prompt, identical for all conditions: the Android-control instruction listing the JSON action schemas (hash `687350b6…`).

User turn = one image followed by text. The text is the only thing that differs:

| Condition | User text |
|---|---|
| A | `Choose the next action.` |
| B | `Goal: <goal>`, `Previous actions:`, then `1. {…}` … up to three compact JSON actions, or `none`; then `Choose the next action.` |
| C | `Instruction: <step instruction>`, then `Choose the next action.` |

So removing information can be done by editing this text alone. Image preprocessing, coordinates (targets are normalised 0–1 and do not depend on the prompt) and the action format are unaffected.

## Inference and scoring code

- Training-time generation: `lora/train_masked.py`, function `generation()`: batch 1, greedy, 96 new tokens, bfloat16, one image, chat template with generation prompt.
- Parser `strict()`: the raw output must be exactly one JSON object with the exact keys of its action type; anything else is invalid and scored wrong.
- Scorer `score()`: action type must match; click and long-press within 0.14 normalised distance; scroll direction exact; typed text and app name exact after trimming and case-folding; back, home and wait by type alone.
- The cross-condition script imports these functions from `train_masked.py`; it does not copy or change them.

One difference between how the stored predictions were made and how new ones are made: the stored ones came from the model in memory at the end of training; new ones load the saved adapter into a fresh base model. The smoke test checks that the two give the same outputs before any stored prediction is reused.

## Stored native predictions

All 18 files (9 checkpoints × validation and probe-labelled) have the expected row count and the same example order as the data files. One invalid output in total (goal + history, seed 1, validation).
