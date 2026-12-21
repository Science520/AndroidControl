#!/bin/bash
set -euo pipefail
umask 077
ulimit -c 0
cd "$(dirname "$0")"
W=$PWD
cd ../../../..
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
exec >> "$W/private/live.log" 2>&1
trap 'echo "$?" > "$W/private/live.exit"' EXIT
date -u
python -Bu "$W/live_client.py"
echo 0 >"$W/private/driver.exit"
