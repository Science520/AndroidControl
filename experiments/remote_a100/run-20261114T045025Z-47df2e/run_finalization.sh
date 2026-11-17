#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN=/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T045025Z-47df2e
exec > >(tee -a "$RUN/logs/finalization.log") 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$RUN/finalization.exit"; date -u +%FT%TZ > "$RUN/finished_at.txt"' EXIT
printf '%s\n' "$$" > "$RUN/runner.pid"
printf 'run=%s pid=%s started=%s\n' "$RUN" "$$" "$(date -u +%FT%TZ)"
export PYTHONPATH="$PWD/src:$PWD/experiments/pilot_20"
export CUDA_VISIBLE_DEVICES=""
experiments/remote_a100/runtime/review-env/bin/python -u -B "$RUN/preflight.py"
experiments/remote_a100/runtime/review-env/bin/python -u -B experiments/remote_a100/scripts/finish_review.py --config experiments/remote_a100/runtime/review/config.yaml --session experiments/remote_a100/runtime/review/state/pilot_reviews/source-reconciliation-20261113T160734.536019Z-d549a4
