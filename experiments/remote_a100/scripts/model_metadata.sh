#!/usr/bin/env bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN_DIR=$(cat /tmp/ac_remote_run_path)
exec > >(tee -a "$RUN_DIR/logs/model_metadata.log") 2>&1
trap 'code=$?; echo "$(date -u +%FT%TZ) metadata exit=$code"; echo "$code" > "$RUN_DIR/metadata.exit"' EXIT
export CUDA_VISIBLE_DEVICES=""
export HF_HUB_DISABLE_IMPLICIT_TOKEN=1
python -u experiments/remote_a100/scripts/download_models.py --models experiments/pilot_20/configs/models.yaml --destination "$PWD/experiments/remote_a100/runtime/models" --run "$RUN_DIR/evidence" --metadata-only
