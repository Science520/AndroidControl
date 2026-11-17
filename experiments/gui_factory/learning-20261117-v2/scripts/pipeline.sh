#!/bin/bash
set -euo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
out=experiments/gui_factory/learning-20261117-v2
trap 'code=$?; printf "%s\n" "$code" > "$out/logs/pipeline.exit"' EXIT
for attempt in $(seq 1 360); do
  if test -f "$out/data/acquisition_summary.json"; then break; fi
  if (( attempt % 6 == 1 )); then date -u '+%FT%TZ waiting for bounded source acquisition'; fi
  sleep 10
done
test -f "$out/data/acquisition_summary.json"
PYTHONPATH="$out/deps_cpu:src" experiments/remote_a100/runtime/review-env/bin/python -u "$out/scripts/validate_pool.py" > "$out/logs/eligibility.log" 2>&1
python -c 'import json; assert json.load(open("experiments/gui_factory/learning-20261117-v2/data/eligibility.json"))["passed"], "data eligibility gate failed"'
# Seal all data/protocol identities before training.
python "$out/scripts/freeze.py"
bash "$out/scripts/run_training.sh" smoke smoke-v1
python -c 'import json; assert json.load(open("experiments/gui_factory/learning-20261117-v2/leases/smoke-v1/restoration_report.json"))["verified"]'
bash "$out/scripts/run_training.sh" b1 b1-v1
python "$out/scripts/finish.py"
