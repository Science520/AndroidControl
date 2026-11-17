#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
R=experiments/remote_a100/native-grounding-20261114T092631Z
exec > "$R/logs/prepare.log" 2>&1
echo "$(date -u +%FT%TZ) run=$R pid=$$"
echo $$ > "$R/runner.pid"
trap 'code=$?; echo "$code" > "$R/prepare.exit"; echo "$(date -u +%FT%TZ) exit=$code"' EXIT
source experiments/remote_a100/holder-lifecycle-20261114T050646Z-89da2b/science_cache_env.sh
export CUDA_VISIBLE_DEVICES='' HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
nvidia-smi --query-gpu=index,uuid,memory.used,utilization.gpu --format=csv > "$R/gpu_before.csv"
experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python "$R/prepare.py"
