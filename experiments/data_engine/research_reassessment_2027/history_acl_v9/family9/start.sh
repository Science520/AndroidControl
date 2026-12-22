#!/bin/bash
set -eu
umask 077
cd "$(dirname "$0")"/..
W=$PWD
cd ../../../..
git ls-files --error-unmatch "$W/family9/inputs.json"
test ! -e "$W/private/family/charges.jsonl"
test ! -e "$W/private/family/state.json"
tmux new-session -d -s ac-acl-v9-family -c "$PWD" "umask 077; export PATH=$PATH OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; $(which python) -Bu $W/family9/controller.py run >$W/private/family/queue.log 2>&1;echo \$? >$W/private/family/queue.exit"
