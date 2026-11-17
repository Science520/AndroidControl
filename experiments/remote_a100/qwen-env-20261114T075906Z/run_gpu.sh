#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN="$PWD/experiments/remote_a100/qwen-env-20261114T075906Z"
: "${TMUX:?Run this launcher inside ac_eval tmux}"
MODE="${1:?smoke, development or full}"
ALLOCATION="${2:?Absolute allocation JSON path}"
source experiments/remote_a100/holder-lifecycle-20261114T050646Z-89da2b/science_cache_env.sh
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export PYTHONPATH="$RUN:$PWD/experiments/pilot_20"
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export CUDA_VISIBLE_DEVICES
CUDA_VISIBLE_DEVICES=$("$RUN/venv/bin/python" -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["gpu_uuid"])' "$ALLOCATION")
JOB="$RUN/executions/$(date -u +%Y%m%dT%H%M%SZ)-$MODE-$$"
mkdir -p "$JOB"
exec > >(tee -a "$JOB/execution.log") 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$JOB/exit.status"; nvidia-smi --query-gpu=index,uuid,memory.used,utilization.gpu --format=csv > "$JOB/gpu_after.csv"' EXIT
printf 'run=%s pid=%s started=%s\n' "$JOB" "$$" "$(date -u +%FT%TZ)"
printf '%s\n' "$$" > "$JOB/runner.pid"
EXTRA=()
if [[ "$MODE" == full ]]; then EXTRA=(--smoke-receipt "${3:?Successful development qwen3b_smoke_test.json path}"); fi
"$RUN/venv/bin/python" -u -B "$RUN/qwen3b_smoke_test.py" --mode "$MODE" --allocation "$ALLOCATION" --out "$JOB/result" "${EXTRA[@]}"
