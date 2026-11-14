#!/usr/bin/env bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN_DIR=$(cat /tmp/ac_remote_run_path)
exec > >(tee -a "$RUN_DIR/logs/create_review.log") 2>&1
trap 'code=$?; echo "$(date -u +%FT%TZ) create_review exit=$code"; echo "$code" > "$RUN_DIR/create_review.exit"' EXIT
export PYTHONPATH="$PWD/src:$PWD/experiments/pilot_20"
export CUDA_VISIBLE_DEVICES=""
test "$(cat "$RUN_DIR/reconciliation_tests.exit")" = 0
test "$(cat "$RUN_DIR/migrate.exit")" = 0
experiments/remote_a100/runtime/review-env/bin/python -u -B experiments/remote_a100/scripts/create_review_project.py
