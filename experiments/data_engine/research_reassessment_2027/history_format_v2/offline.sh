#!/bin/bash
set -euo pipefail
umask 077
F=experiments/data_engine/research_reassessment_2027/history_format_v2
export CUDA_VISIBLE_DEVICES='' HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONNOUSERSITE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false PYTHONDONTWRITEBYTECODE=1
if [[ "$1" == 9 ]]; then
  export PYTHONPATH=''
  export LD_PRELOAD="$(python -B -c 'import sys;print(sys.base_prefix)')/lib/libstdc++.so.6"
  py="$F/../history_transfer_20261216/private/env/bin/python"
else
  export PYTHONPATH=experiments/gui_factory/learning-20261117-v2/deps
  py=experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python
fi
shift
exec "$py" -Bu "$F/$@"
