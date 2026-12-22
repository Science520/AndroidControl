#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
export CUDA_VISIBLE_DEVICES='' HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
bash cpu9.sh preflight9.py arch
cd ../../../..
bash experiments/data_engine/research_reassessment_2027/history_acl_v3/offline.sh 3 ../history_acl_v9/preflight9.py processors
