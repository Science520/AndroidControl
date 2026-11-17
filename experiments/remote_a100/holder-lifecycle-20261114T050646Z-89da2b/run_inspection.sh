#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN="$PWD/experiments/remote_a100/holder-lifecycle-20261114T050646Z-89da2b"
exec > >(tee -a "$RUN/logs/lifecycle_inspection.log") 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$RUN/lifecycle_inspection.exit"' EXIT
printf 'run=%s pid=%s started=%s\n' "$RUN" "$$" "$(date -u +%FT%TZ)"
export CUDA_VISIBLE_DEVICES=""
python -u -B "$RUN/inspect_lifecycle.py"
