#!/usr/bin/env bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
FIX_DIR=$(cat /tmp/ac_port_fix_run)
exec > >(tee -a "$FIX_DIR/logs/validation.log") 2>&1
trap 'code=$?; echo "$code" > "$FIX_DIR/validation.exit"' EXIT
experiments/remote_a100/runtime/review-env/bin/python -u -B experiments/remote_a100/port_fix_scripts/validate.py
