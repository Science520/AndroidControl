#!/bin/bash
set -euo pipefail
umask 077
export CUDA_VISIBLE_DEVICES='' PYTHONPATH='' PYTHONNOUSERSITE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
A=experiments/data_engine/research_reassessment_2027/history_transfer_20261216
J=$A/private
export LD_PRELOAD="$(python -B -c 'import sys;print(sys.base_prefix)')/lib/libstdc++.so.6"
exec "$J/env/bin/python" -Bu "$A/$@"
