#!/bin/bash
set -euo pipefail
umask 077
ulimit -c 0
cd "$(dirname "$0")"
W=$PWD
cd ../../../..
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
case "$1" in
 check) python -Bu "$W/wide_handoff.py" check ;;
 arm) test ! -e "$W/private/wide.armed"
      exec >> "$W/private/wide.log" 2>&1
      trap 'echo "$?" > "$W/private/wide.exit"' EXIT
      python -Bu "$W/wide_handoff.py" arm ;;
 *) exit 2 ;;
esac
