# Inference readiness: not validated

No model weights are present and quota is unverified. No model-loading smoke test or native processor tensor-shape check was run. No CUDA context was created. Package metadata for the current shell Python is in environment_inventory.json; it is not proof of a valid experiment environment. Label Studio's environment was not modified.

Future execution requires a separate experiment environment, verified model files, official Qwen/SmolVLM2 native processors, actual tensor-dimension and GPU memory checks, strict normalized output parsing, and development screenshots before pilot inference. UI-TARS needs a separately validated native prompt/coordinate adapter; the old generic JSON/0–1000 assumptions are not validated for its native resized-pixel outputs. Do not use the existing Mac/MPS model settings for remote A100 inference. Preserve exact prompt/model hashes and a CUDA-specific run configuration only after the corresponding gates pass.
