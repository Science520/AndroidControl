#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
W=$PWD
cd ../../../..
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
exec python -Bu "$W/cycle.py" "$@" >> "$W/private/cycle.log" 2>&1
