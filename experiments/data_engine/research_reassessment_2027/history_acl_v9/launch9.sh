#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
W=$PWD
cd ../../../..
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
git ls-files --error-unmatch "$W/manifest9.json"
test ! -e "$W/private/budget.jsonl"
bash "$W/start9.sh"
for k in $(seq 1 120);do
 if python -B -c 'import json,sys;d=json.load(open(sys.argv[1]));assert d["holders_ok"] and d["cleanup_verified"] and d["state"]=="PREPARING"' "$W/private/status.json" 2>/dev/null;then
  tmux new-session -d -s ac-acl-v9-client -c "$PWD" "umask 077; export PATH=$PATH OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; $(which python) -Bu $W/run9.py execute >$W/private/client.log 2>&1;echo \$? >$W/private/client.exit"
  exit 0
 fi
 sleep 2
done
exit 1
