#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN="$PWD/experiments/remote_a100/grounding-diagnostic-20261114T091006Z"
source experiments/remote_a100/holder-lifecycle-20261114T050646Z-89da2b/science_cache_env.sh
export CUDA_VISIBLE_DEVICES="" MPLCONFIGDIR="$PWD/experiments/remote_a100/runtime/cache/matplotlib" PYTHONDONTWRITEBYTECODE=1
exec > >(tee -a "$RUN/logs/report.log") 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$RUN/report.exit"' EXIT
python -u -B "$RUN/score_and_report.py"
