#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
W=$PWD
cd ../../../..
tmux has-session -t '=ac-acl-v4-flow'
tmux has-session -t '=ac-acl-v4-watch'
test ! -e "$W/private/STOP_AFTER_PHASE"
test ! -e "$W/private/tables.ok"
tmux new-session -d -s ac-acl-v4-route -c "$PWD" "umask 077; PATH=$PATH OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 $(which python) -Bu $W/route4.py >> $W/private/route.log 2>&1; echo \$? >> $W/private/route.exit"
