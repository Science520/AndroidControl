#!/bin/bash
set -euo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
out=experiments/gui_factory/learning-20261117-b1-full
export CUDA_VISIBLE_DEVICES=''
python -u "$out/operations/analyze_results.py" > "$out/logs/result_analysis.log" 2>&1
python -u "$out/operations/selection_feasibility.py" > "$out/logs/selection_feasibility.log" 2>&1
experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python -u "$out/operations/verify_checkpoints.py" > "$out/logs/checkpoint_verification.log" 2>&1
python -u "$out/operations/finalize.py"
