#!/bin/bash
set -euo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
stage=${1:?smoke or b1 required}
run_id=${2:?unique lease name required}
lease_dir="experiments/gui_factory/learning-20261117-v2/leases/$run_id"
export PYTHONPATH=experiments/gui_factory/learning-20261117-v2/deps HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
# Independent watchdog remains authoritative if this shell or lease owner crashes.
trap 'python experiments/gui_factory/resource_manager/release_gpu_lease.py "$lease_dir" >> "$lease_dir/exit_trap.log" 2>&1 || true' EXIT
python experiments/gui_factory/resource_manager/acquire_gpu_lease.py --directory "$lease_dir" --memory-gib 24 --timeout 3600 -- experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python -u experiments/gui_factory/learning-20261117-v2/scripts/train_bc.py --mode "$stage"
