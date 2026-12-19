#!/bin/bash
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
root=$(realpath "$here/../../../..")
export CUDA_VISIBLE_DEVICES='' HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONNOUSERSITE=1
export PYTHONPATH="$root/experiments/gui_factory/learning-20261117-v2/deps:$here/../history_acl_v5"
export TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=6 MKL_NUM_THREADS=6 OPENBLAS_NUM_THREADS=1
export HF_HOME="$here/private/hf" TORCH_HOME="$here/private/torch"
script=gemma.py
if [[ "${1:-}" == --diagnose ]]; then
  script=diagnose.py
  shift
fi
exec nice -n 15 "$root/experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python" -Bu "$here/$script" "$@"
