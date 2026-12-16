#!/bin/bash
set -euo pipefail
umask 077
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
A=experiments/data_engine/research_reassessment_2027/history_transfer_20261216
J=$A/private
exec > "$J/stages.log" 2>&1
trap 'echo $? > "$J/stages.exit"' EXIT
date -u
bash "$A/launch.sh" A A
sha256sum --quiet -c "$A/FREEZE.sha256"
python -Bu "$A/stats.py" A
date -u
