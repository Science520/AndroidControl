#!/bin/bash
set -euo pipefail
umask 077
ulimit -c 0
cd "$(dirname "$0")"
W=$PWD
cd ../../../..
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
exec >> "$W/private/follow.log" 2>&1
trap 'echo "$?" > "$W/private/follow.exit"' EXIT
date -u
python -Bu "$W/follow5.py"
date -u
