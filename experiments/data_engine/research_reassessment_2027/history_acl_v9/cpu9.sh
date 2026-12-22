#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
export CUDA_VISIBLE_DEVICES='' HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONNOUSERSITE=1 TOKENIZERS_PARALLELISM=false OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
exec ../history_transfer_20261216/private/env/bin/python -Bu "$@"
