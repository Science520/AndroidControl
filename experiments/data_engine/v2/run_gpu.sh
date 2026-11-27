#!/usr/bin/env bash
# GPU stages of data engine v2. Must be launched through resource_manager/acquire_gpu_lease.py (v3).
set -euo pipefail
[ -n "${GUI_GPU_LEASE:-}" ] || { echo "refusing to run without a v3 GPU lease"; exit 2; }
cd "$(dirname "$0")"
PY=../../remote_a100/qwen-env-20261114T075906Z/venv/bin/python
export OMP_NUM_THREADS=16 TOKENIZERS_PARALLELISM=false
nvidia-smi --query-gpu=uuid,memory.used,utilization.gpu --format=csv,noheader
for s in ${STAGES:-b_align c_mine d_utility h_history}; do
  echo "== $s start $(date -u +%FT%TZ)"; $PY -u $s.py; echo "== $s end $(date -u +%FT%TZ) peak"; 
done
echo GPU_STAGES_DONE
