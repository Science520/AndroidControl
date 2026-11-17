# Qwen inference environment prepared — CPU validation passed

Preparation directory: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/qwen-env-20261114T075906Z`. Dedicated virtual environment: `venv/`. Python 3.12.12; no system-site-packages. Installation, dependency check and CPU validation/tests exited 0. Existing Label Studio, annotation and genuine research training environments were not modified. All packages, caches, logs and temporary files reside under science. Shared filesystem capacity was sufficient; personal quota remains unknown.

## Pinned environment

- torch: `2.6.0+cu124`
- torchvision: `0.21.0+cu124`
- transformers: `4.51.3`
- accelerate: `1.6.0`
- qwen-vl-utils: `0.0.11`
- Pillow: `11.2.1`
- numpy: `2.2.5`

All direct and transitive installed versions are recorded in dependency_lock.txt. install.sh preserves the original installation commands and explicit PyTorch CUDA 12.4 index; the remaining dependencies use PyPI. torch 2.6.0/torchvision 0.21.0 pairing is documented at https://pytorch.org/get-started/previous-versions/ . Native Qwen support is documented at https://huggingface.co/docs/transformers/v4.51.3/en/model_doc/qwen2_5_vl . SDPA is selected; flash-attn is neither installed nor required. GPU execution compatibility remains untested.

## CPU evidence

All 13 local model files rehashed against the verified receipt; safetensors index references both available weight shards. Config `Qwen2_5_VLConfig`, tokenizer `Qwen2TokenizerFast`, native processor `Qwen2_5_VLProcessor` loaded locally with offline flags and trust_remote_code=false. Model implementation imported but full model never constructed or loaded. CUDA initialization was explicitly trapped; torch.cuda.is_initialized() remained false and no /dev/nvidia device descriptors were open.

Original screenshot processor shapes: `{"input_ids": [1, 1400], "attention_mask": [1, 1400], "pixel_values": [5088, 1176], "image_grid_thw": [1, 3]}`. Image grid: `[[1, 106, 48]]`. Input tensors remained on CPU. Full processor configuration is in cpu_validation.json. Synthetic development-only UI and two instructions were prepared independently of all approved episodes; evaluator target boxes are isolated and loaded only after model generation.

Strict JSON/unit-coordinate adapter tests and existing evaluator tests passed; existing collector integration test passed in the unchanged annotation test environment. Test counts and timing are in logs/cpu_validation.log. Tests cover malformed/duplicate JSON, booleans, NaN, out-of-range coordinates, unsupported code fences, abstention, normalized-to-original-pixel conversion and half-open boundary behavior. No clamping or unit inference occurs.

The prior official prerequisite audit remains experiments/remote_a100/run-20261114T055758Z-04a2b4: latest canonical checkpoint 6d37189251d73eaa51bd217f6f803b0a7525dfc0a2f108c7bddae7fa9dda36bb, 19 groups/76 instructions/15 episodes, rejected Task 2 excluded. Dataset seal rechecked during CPU validation. No annotations, canonical dataset, or evaluator ground truth were modified.

## Revision discrepancy

Verified local/upstream revision is **66285546d2b821cf421d4f5eb2576359d3770cd3**. The task text's `66285546d2b821cf4214d5f5eb2576359d3770cd3` differs. No model was downloaded or substituted to match that typo; the verified manifest is authoritative.

## Prepared execution and limits

qwen3b_smoke_test.py supports smoke, development and full modes. run_gpu.sh requires persistent tmux, a genuine unexpired exclusive allocation and an unoccupied GPU UUID. Full evaluation requires successful development grounding plus matching prompt/config/dependency/adapter/evaluator hashes. Frozen CPU-tested configuration is in model_config.yaml; any change after development invalidates its receipt.

GPU loading: **not run**. GPU smoke/development: **not run**. Full evaluation: **not run**. Latency/peak CUDA memory/model performance: **not measured**. GPU scripts are prepared and CPU-tested, not certified by a live GPU run. No training or additional model weights downloaded. No genuine job/holder signal, cancellation or restart occurred. No holder restoration obligation was introduced.

See evaluation_commands.md for exact sequential tmux commands and metric definitions. Scheduler clients/configuration were unavailable: gpu_allocation_instructions.md documents the required administrator/platform reservation evidence without inventing a queue or scheduler command. Idle VRAM or momentary low utilization is not allocation evidence.

## Monitoring

`/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_eval`

`tail -n 80 /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/qwen-env-20261114T075906Z/logs/cpu_validation.log`

`cat /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/qwen-env-20261114T075906Z/install.exit /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/qwen-env-20261114T075906Z/cpu_validation.exit`
