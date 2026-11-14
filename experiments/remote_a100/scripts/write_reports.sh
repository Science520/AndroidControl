#!/usr/bin/env bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN_DIR=${AC_RUN_DIR:-$(cat /tmp/ac_remote_run_path)}
exec > >(tee -a "$RUN_DIR/logs/report_generation.log") 2>&1
trap 'code=$?; echo "$(date -u +%FT%TZ) reports exit=$code"; echo "$code" > "$RUN_DIR/reports.exit"' EXIT
export CUDA_VISIBLE_DEVICES=""
python -u experiments/remote_a100/scripts/write_reports.py
