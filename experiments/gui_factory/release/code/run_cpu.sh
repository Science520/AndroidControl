#!/usr/bin/env bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
export CUDA_VISIBLE_DEVICES=''
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/src"
exec experiments/remote_a100/runtime/review-env/bin/python -u "experiments/gui_factory/scripts/$1.py"
