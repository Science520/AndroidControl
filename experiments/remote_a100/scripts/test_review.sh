#!/usr/bin/env bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN_DIR=$(cat /tmp/ac_remote_run_path)
exec > >(tee -a "$RUN_DIR/logs/reconciliation_tests.log") 2>&1
trap 'code=$?; echo "$(date -u +%FT%TZ) tests exit=$code"; echo "$code" > "$RUN_DIR/reconciliation_tests.exit"' EXIT
export PYTHONPATH="$PWD/src:$PWD/experiments/pilot_20"
export CUDA_VISIBLE_DEVICES=""
echo "$(date -u +%FT%TZ) stage=source_reconciliation_regression_tests"
experiments/remote_a100/runtime/review-env/bin/python -B -m pytest -q tests experiments/pilot_20/tests -o cache_dir="$RUN_DIR/pytest_reconciliation_cache"
