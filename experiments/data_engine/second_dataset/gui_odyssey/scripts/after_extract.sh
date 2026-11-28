#!/bin/bash
cd "$(dirname "$0")/.." || exit 1
until grep -q "EXTRACT_DONE" logs/7z_extract.log; do sleep 30; done
PY=/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python
tail -12 logs/7z_extract.log; OMP_NUM_THREADS=1 $PY scripts/verify_extraction.py && OMP_NUM_THREADS=1 $PY train/build_data_go.py; echo AFTER_EXTRACT_DONE rc=$?
