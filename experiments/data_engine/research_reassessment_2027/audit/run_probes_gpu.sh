#!/usr/bin/env bash
# Frozen-feature probe analyses for the reassessment. Launch only through resource_manager/acquire_gpu_lease.py (v3).
set -uo pipefail
[ -n "${GUI_GPU_LEASE:-}" ] || { echo "refusing to run without a v3 GPU lease"; exit 2; }
cd "$(dirname "$0")"
PY=../../../remote_a100/qwen-env-20261114T075906Z/venv/bin/python
export OMP_NUM_THREADS=4
nvidia-smi --query-gpu=uuid,memory.used,utilization.gpu --format=csv,noheader
echo "== ladder start $(date -u +%FT%TZ)"; $PY -u natural_audit.py probes > natural_probes.log 2>&1; echo "ladder exit $?"
echo "== pilot start $(date -u +%FT%TZ)"; $PY -u sufficiency_selection_pilot.py > sufficiency_selection_pilot.log 2>&1; echo "pilot exit $?"
echo "== end $(date -u +%FT%TZ)"; echo PROBES_DONE
