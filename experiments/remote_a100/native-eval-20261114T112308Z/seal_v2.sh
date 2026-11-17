#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
R=experiments/remote_a100/native-eval-20261114T112308Z
exec > "$R/logs/seal_v2.log" 2>&1
trap 'echo $? > "$R/seal_v2.exit"' EXIT
echo "$(date -u +%FT%TZ) pid=$$ run=$R"
python "$R/seal_v2.py"
