#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN="$PWD/experiments/remote_a100/run-20261114T045025Z-47df2e"
exec > >(tee -a "$RUN/logs/resources.log") 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$RUN/resources.exit"' EXIT
printf 'run=%s pid=%s started=%s\n' "$RUN" "$$" "$(date -u +%FT%TZ)"
python -u -B "$RUN/inspect_resources.py"
