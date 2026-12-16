#!/bin/bash
set -euo pipefail
umask 077
A=experiments/data_engine/research_reassessment_2027/history_transfer_20261216
J=$A/private
exec > "$J/pass.log" 2>&1
trap 'echo $? > "$J/pass.exit"' EXIT
while ! test -s "$J/stages.exit"; do sleep 2; done
test "$(cat "$J/stages.exit")" = 0
if ! python -B -c "import json; assert json.load(open('$A/gate_A.json'))['pass']"; then
  echo "Gate A closed, no download"
  exit 0
fi
python -Bu "$A/official.py" > "$J/download.log" 2>&1
date -u
