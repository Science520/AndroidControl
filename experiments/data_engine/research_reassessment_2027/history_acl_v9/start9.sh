#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
W=$PWD
cd ../../../..
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
test ! -e "$W/private/STOP_AFTER_PHASE"
if ! tmux has-session -t '=ac-acl-v9-watch' 2>/dev/null; then
  test ! -e "$W/private/witness.jsonl"
  tmux new-session -d -s ac-acl-v9-watch -c "$PWD" "umask 077; PATH=$PATH $(which python) -Bu $W/witness.py >> $W/private/witness.log 2>&1"
fi
sleep 5
test -s "$W/private/witness.jsonl"
tmux new-session -d -s ac-acl-v9-flow -c "$PWD" "umask 077; PATH=$PATH OPENBLAS_NUM_THREADS=1 $(which python) -Bu $W/live_flow.py >> $W/private/flow.log 2>&1"
