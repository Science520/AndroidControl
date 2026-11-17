#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
R=experiments/remote_a100/native-eval-20261114T112308Z
exec > "$R/logs/run.log" 2>&1
trap 'c=$?; echo "$c" > "$R/run.exit"; nvidia-smi --query-gpu=index,uuid,memory.used,utilization.gpu --format=csv > "$R/gpu_after.csv"; nvidia-smi --query-compute-apps=gpu_uuid,pid --format=csv > "$R/gpu_processes_after.csv"; echo "$(date -u +%FT%TZ) exit=$c"' EXIT
echo "$(date -u +%FT%TZ) run=$R pid=$$"
source experiments/remote_a100/holder-lifecycle-20261114T050646Z-89da2b/science_cache_env.sh
python "$R/prepare.py"
export CUDA_VISIBLE_DEVICES=GPU-85ad0f3d-6017-50ba-720c-e4016c54ae3b HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python "$R/infer.py"
