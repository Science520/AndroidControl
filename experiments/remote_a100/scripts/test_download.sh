#!/usr/bin/env bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN_DIR=${AC_RUN_DIR:-$(cat /tmp/ac_remote_run_path)}
exec > >(tee -a "$RUN_DIR/logs/download_tests.log") 2>&1
trap 'code=$?; echo "$(date -u +%FT%TZ) download_tests exit=$code"; echo "$code" > "$RUN_DIR/download_tests.exit"' EXIT
export CUDA_VISIBLE_DEVICES=""
python -B -m pytest -q experiments/remote_a100/tests -o cache_dir="$RUN_DIR/pytest_download_cache"
