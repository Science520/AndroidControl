#!/usr/bin/env bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
export CUDA_VISIBLE_DEVICES=''
export PYTHONDONTWRITEBYTECODE=1
run_dir=experiments/remote_a100/post-annotation-20261115
trap 'code=$?; printf "%s\n" "$code" > "$run_dir/report.exit"' EXIT
exec > "$run_dir/report.log" 2>&1
experiments/remote_a100/runtime/review-env/bin/python -u "$run_dir/report.py"
