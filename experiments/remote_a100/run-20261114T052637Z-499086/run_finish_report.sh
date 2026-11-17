#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN="$PWD/experiments/remote_a100/run-20261114T052637Z-499086"
source "$PWD/experiments/remote_a100/holder-lifecycle-20261114T050646Z-89da2b/science_cache_env.sh"
export CUDA_VISIBLE_DEVICES=""
exec > >(tee -a "$RUN/logs/completion_report.log") 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$RUN/completion_report.exit"' EXIT
printf 'run=%s pid=%s started=%s\n' "$RUN" "$$" "$(date -u +%FT%TZ)"
python -u -B "$RUN/finish_download_report.py"
