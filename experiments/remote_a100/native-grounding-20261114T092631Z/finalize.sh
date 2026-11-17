#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
R=experiments/remote_a100/native-grounding-20261114T092631Z
exec > "$R/logs/finalize.log" 2>&1
trap 'code=$?; echo "$code" > "$R/finalize.exit"; echo "$(date -u +%FT%TZ) exit=$code"' EXIT
echo "$(date -u +%FT%TZ) pid=$$ run=$R"
python "$R/finalize.py"
