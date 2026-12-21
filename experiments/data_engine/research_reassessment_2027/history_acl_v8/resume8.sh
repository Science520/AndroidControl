#!/bin/bash
set -euo pipefail
umask 077
ulimit -c 0
cd "$(dirname "$0")"
W=$PWD
cd ../../../..
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
exec >> "$W/private/driverQ.log" 2>&1
trap 'echo "$?" > "$W/private/driverQ.exit"' EXIT
date -u
until test -s "$W/private/driver.exit";do sleep 5;done
sleep 10
python -Bu "$W/driverQ.py" run
echo 0 >"$W/private/driver.exit"
