#!/bin/bash
set -euo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
out=experiments/gui_factory/learning-20261117-b1-full
export PYTHONPATH=experiments/gui_factory/learning-20261117-v2/deps HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
lease_dir="$out/leases/b1-full-v3"
trap 'python experiments/gui_factory/resource_manager/v2/release_gpu_lease.py "$lease_dir" >> "$lease_dir/exit_trap.log" 2>&1 || true' EXIT
python experiments/gui_factory/resource_manager/v2/acquire_gpu_lease.py --directory "$lease_dir" --memory-gib 24 --timeout 3600 -- experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python -u "$out/scripts/train_bc.py" --mode b1
python "$out/operations/finish.py"
