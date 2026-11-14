#!/usr/bin/env bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN_DIR=${AC_RUN_DIR:-$(cat /tmp/ac_remote_run_path)}
exec > >(tee -a "$RUN_DIR/logs/sealing.log") 2>&1
trap 'code=$?; echo "$(date -u +%FT%TZ) sealing exit=$code"; echo "$code" > "$RUN_DIR/sealing.exit"' EXIT
export PYTHONPATH="$PWD/src:$PWD/experiments/pilot_20"
export CUDA_VISIBLE_DEVICES=""
experiments/remote_a100/runtime/review-env/bin/python -u -B experiments/remote_a100/scripts/seal_preparation.py
