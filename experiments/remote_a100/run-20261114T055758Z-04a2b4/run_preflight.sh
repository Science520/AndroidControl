#!/bin/bash
set -Eeuo pipefail
cd "/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl"
RUN="/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T055758Z-04a2b4"
source experiments/remote_a100/holder-lifecycle-20261114T050646Z-89da2b/science_cache_env.sh
export CUDA_VISIBLE_DEVICES=""
export PYTHONPATH="$PWD/src:$PWD/experiments/pilot_20"
exec > >(tee -a "$RUN/logs/preflight.log") 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$RUN/preflight.exit"' EXIT
printf '%s\n' "$$" > "$RUN/runner.pid"
printf 'run=%s pid=%s started=%s\n' "$RUN" "$$" "$(date -u +%FT%TZ)"
experiments/remote_a100/runtime/review-env/bin/python -u -B "$RUN/preflight.py"
