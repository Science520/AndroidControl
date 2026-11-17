#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN="$PWD/experiments/remote_a100/run-20261114T045025Z-47df2e"
exec > >(tee -a "$RUN/logs/dataset.log") 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$RUN/dataset.exit"' EXIT
printf 'run=%s pid=%s started=%s\n' "$RUN" "$$" "$(date -u +%FT%TZ)"
export PYTHONPATH="$PWD/src:$PWD/experiments/pilot_20"
export CUDA_VISIBLE_DEVICES=""
experiments/remote_a100/runtime/review-env/bin/python -u -B "$RUN/verify_dataset.py"
