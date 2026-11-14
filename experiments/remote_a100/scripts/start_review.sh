#!/usr/bin/env bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
export PYTHONPATH="$PWD/src:$PWD/experiments/pilot_20"
export PYTHONDONTWRITEBYTECODE=1
export CUDA_VISIBLE_DEVICES=""
# Browser origin differs from the remote listener because SSH forwards 8081 -> 8080.
export LABEL_STUDIO_HOST="http://127.0.0.1:8081"
RUN_DIR=$(cat /tmp/ac_remote_run_path)
echo "$(date -u +%FT%TZ) starting isolated Label Studio on loopback:8080"
exec experiments/remote_a100/runtime/review-env/bin/python -B -m androidcontrol_annotation.cli --config experiments/remote_a100/runtime/review/config.yaml start >> "$RUN_DIR/logs/review_service.log" 2>&1
