#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
R=experiments/remote_a100/native-eval-20261114T112308Z
exec > "$R/logs/score.log" 2>&1
trap 'c=$?; echo "$c" > "$R/score.exit"; echo "$(date -u +%FT%TZ) exit=$c"' EXIT
export MPLCONFIGDIR="$PWD/experiments/remote_a100/runtime/cache/matplotlib"
echo "$(date -u +%FT%TZ) pid=$$"
python "$R/score.py"
