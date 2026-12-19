#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
exec >> private/queue.log 2>&1
date -u
until [ -s private/s.eligible ];do sleep 15;done
until [ -s base_q.json ] && [ -s base_g.json ];do sleep 20;done
bash go.sh development qg
date -u
if python -c 'import json;assert json.load(open("private/s.eligible"))["passed"]'; then
 bash go.sh s 10 9000 4700
fi
date -u
