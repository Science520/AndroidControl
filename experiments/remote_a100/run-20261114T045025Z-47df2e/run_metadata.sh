#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN="$PWD/experiments/remote_a100/run-20261114T045025Z-47df2e"
exec > >(tee -a "$RUN/logs/model_metadata.log") 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$RUN/model_metadata.exit"' EXIT
printf 'run=%s pid=%s started=%s\n' "$RUN" "$$" "$(date -u +%FT%TZ)"
export CUDA_VISIBLE_DEVICES=""
export HF_HUB_DISABLE_IMPLICIT_TOKEN=1
python -u -B experiments/remote_a100/scripts/download_models.py --models experiments/pilot_20/configs/models.yaml --destination "$PWD/experiments/remote_a100/runtime/models" --run "$RUN/model_metadata" --metadata-only
