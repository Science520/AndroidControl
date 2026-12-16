#!/bin/bash
set -euo pipefail
umask 077
A=experiments/data_engine/research_reassessment_2027/history_transfer_20261216
J=$A/private
exec > "$J/xet.log" 2>&1
trap 'echo $? > "$J/xet.exit"' EXIT
export HF_HOME="$PWD/$J/hfcache" HF_ENDPOINT=https://huggingface.co HF_HUB_DISABLE_IMPLICIT_TOKEN=1 HF_XET_NUM_CONCURRENT_RANGE_GETS=8 HF_HUB_DOWNLOAD_TIMEOUT=150 HF_HUB_ETAG_TIMEOUT=60
unset HF_TOKEN
python -Bu "$A/xet_cache.py"
