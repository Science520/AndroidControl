#!/bin/bash
set -euo pipefail
umask 077
F=experiments/data_engine/research_reassessment_2027/history_acl_v3
P=$F/private
if tmux has-session -t '=ac-acl-v3-flow' 2>/dev/null; then cat "$P/status.json"; exit 0; fi
test ! -e "$P/STOP_AFTER_PHASE"
tmux new-session -d -s ac-acl-v3-flow -c "$PWD" "umask 077; export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; python -Bu $F/driver.py >> $P/flow.log 2>&1; echo \$? >> $P/flow.exit"
python -Bu "$F/observe.py" >> "$P/heartbeat_check.log" 2>&1
