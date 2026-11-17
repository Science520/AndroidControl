#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
R=experiments/remote_a100/native-parser-audit-20261114T113243Z
exec > "$R/logs/audit.log" 2>&1
trap 'c=$?; echo "$c" > "$R/audit.exit"; echo "$(date -u +%FT%TZ) exit=$c"' EXIT
echo "$(date -u +%FT%TZ) run=$R pid=$$"
export CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR="$PWD/experiments/remote_a100/runtime/cache/matplotlib" PYTHONPYCACHEPREFIX="$PWD/experiments/remote_a100/runtime/cache/pycache"
python "$R/audit.py"
