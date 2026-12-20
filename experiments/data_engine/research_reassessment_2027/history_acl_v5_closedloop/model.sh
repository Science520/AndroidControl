#!/bin/bash
set -eu
cd "$(dirname "$0")"
root=$(realpath ../../../..)
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONNOUSERSITE=1
export TOKENIZERS_PARALLELISM=false OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=6 MKL_NUM_THREADS=6
export PYTHONPATH="$root/experiments/gui_factory/learning-20261117-v2/deps:$PWD/../history_acl_v5"
export HF_HOME="$PWD/private/cache"
exec nice -n 15 "$root/experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python" -Bu policy.py "$@"
