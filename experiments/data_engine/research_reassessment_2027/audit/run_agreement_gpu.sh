#!/usr/bin/env bash
# Agreement-only control for the sufficiency-selection pilot. Launch only through resource_manager/acquire_gpu_lease.py (v3).
set -uo pipefail
[ -n "${GUI_GPU_LEASE:-}" ] || { echo "refusing to run without a v3 GPU lease"; exit 2; }
cd "$(dirname "$0")"
export OMP_NUM_THREADS=2
nvidia-smi --query-gpu=uuid,memory.used,utilization.gpu --format=csv,noheader
echo "== agreement control start $(date -u +%FT%TZ) visible=$CUDA_VISIBLE_DEVICES"
ARMS=agreement exec ../../../remote_a100/qwen-env-20261114T075906Z/venv/bin/python -u sufficiency_selection_pilot.py
