#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN="$PWD/experiments/remote_a100/grounding-diagnostic-20261114T091006Z"
ENV="$PWD/experiments/remote_a100/qwen-env-20261114T075906Z"
source experiments/remote_a100/holder-lifecycle-20261114T050646Z-89da2b/science_cache_env.sh
export PYTHONPATH="$RUN:$PWD/experiments/pilot_20"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
export CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
exec > >(tee -a "$RUN/logs/diagnostic.log") 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$RUN/diagnostic.exit"; nvidia-smi --query-gpu=index,uuid,memory.used,utilization.gpu --format=csv > "$RUN/gpu_after.csv"; nvidia-smi --query-compute-apps=gpu_uuid,pid,used_memory --format=csv > "$RUN/gpu_processes_after.csv"' EXIT
printf 'run=%s pid=%s started=%s\n' "$RUN" "$$" "$(date -u +%FT%TZ)"
printf '%s\n' "$$" > "$RUN/runner.pid"
"$ENV/venv/bin/python" -B -m pytest -q "$RUN/test_protocols.py" -p no:cacheprovider --basetemp "$RUN/test_tmp"
export CUDA_VISIBLE_DEVICES=GPU-85ad0f3d-6017-50ba-720c-e4016c54ae3b
"$ENV/venv/bin/python" -u -B "$RUN/infer.py"
