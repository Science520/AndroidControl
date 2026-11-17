#!/bin/bash
set -euo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
out=experiments/gui_factory/learning-20261117-v2
python - <<'PY'
import json,pathlib,hashlib
p=pathlib.Path('experiments/gui_factory/learning-20261117-v2');assert json.loads((p/'runs/smoke/result.json').read_text())['completed'];assert json.loads((p/'leases/smoke-v1/restoration_report.json').read_text())['verified']
cp=p/'runs/smoke/checkpoint-0002'
for n,h in json.loads((cp/'manifest.json').read_text())['files'].items():assert hashlib.file_digest((cp/n).open('rb'),'sha256').hexdigest()==h
PY
export PYTHONPATH="$out/deps" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
lease_dir="$out/leases/b1-v1"
trap 'python experiments/gui_factory/resource_manager/v2/release_gpu_lease.py "$lease_dir" >> "$lease_dir/exit_trap.log" 2>&1 || true' EXIT
python experiments/gui_factory/resource_manager/v2/acquire_gpu_lease.py --directory "$lease_dir" --memory-gib 24 --timeout 3600 -- experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python -u "$out/scripts/train_bc.py" --mode b1
python "$out/scripts/finish.py"
