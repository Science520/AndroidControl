#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
R=experiments/remote_a100/native-review-import-20261114T103500Z
exec > "$R/logs/import.log" 2>&1
trap 'c=$?; echo "$c" > "$R/import.exit"; echo "$(date -u +%FT%TZ) exit=$c"' EXIT
echo "$(date -u +%FT%TZ) pid=$$ run=$R"
python "$R/import_review.py"
