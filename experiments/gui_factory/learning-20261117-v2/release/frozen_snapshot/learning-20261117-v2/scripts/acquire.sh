#!/bin/bash
set -euo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
export PYTHONPATH=src CUDA_VISIBLE_DEVICES=''
experiments/remote_a100/runtime/review-env/bin/python -u experiments/gui_factory/learning-20261117-v2/scripts/acquire_aitw.py > experiments/gui_factory/learning-20261117-v2/logs/acquisition.log 2>&1
