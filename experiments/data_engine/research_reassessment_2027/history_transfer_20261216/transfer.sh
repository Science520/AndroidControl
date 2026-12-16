#!/bin/bash
set -euo pipefail
umask 077
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
A=experiments/data_engine/research_reassessment_2027/history_transfer_20261216
J=$A/private
G=experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python
cxx="$(python -B -c 'import sys;print(sys.base_prefix)')/lib/libstdc++.so.6"
date -u
python -B -c "import sys; sys.path.insert(0,'$A'); from official import authorized;authorized()"
sha256sum --quiet -c "$A/adapter.sha256"
if ! test -f "$A/model.json"; then
  python -Bu "$A/official.py"
fi
if ! test -f "$A/gate_dev.json"; then
  python -Bu "$A/ready.py" freeze dev
  if ! test -d "$J/dev"; then
    LD_PRELOAD="$cxx" bash "$A/launch9.sh" dev dev
  fi
  test "$(cat "$J/dev/driver.exit")" = 0
  python -Bu "$A/development9.py"
fi
bash "$A/cpu9.sh" recheck9.py dev
if ! python -B -c "import json,sys;sys.exit(0 if json.load(open('$A/gate_dev.json'))['pass'] else 1)"; then
  echo 'Development failed. B remains closed.'
  exit 0
fi
python -Bu "$A/forecast.py"
if ! test -s "$A/B9_tokens.json"; then bash "$A/cpu9.sh" bind.py B9; fi
bash "$A/cpu9.sh" ready.py verify B9
for phase in B3 B9; do
  python -Bu "$A/ready.py" freeze "$phase"
  if ! test -d "$J/$phase"; then
    if [[ "$phase" == B3 ]]; then
      PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True bash "$A/launch.sh" B3 B3
    else
      LD_PRELOAD="$cxx" PYTORCH_ALLOC_CONF=expandable_segments:True bash "$A/launch9.sh" B9 B9
    fi
  fi
  test "$(cat "$J/$phase/driver.exit")" = 0
  test -s "$A/${phase}_gpu.json"
done
if ! test -s "$A/transfer.json"; then python -Bu "$A/stats9.py" B; fi
bash "$A/cpu9.sh" recheck9.py B9
(
  export CUDA_VISIBLE_DEVICES="" PYTHONPATH=experiments/gui_factory/learning-20261117-v2/deps HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false PYTHONNOUSERSITE=1
  "$G" -Bu "$A/recheck.py" B3
)
for phase in B3 B9; do python -Bu "$A/format_analysis.py" "$phase"; done
python -Bu "$A/report.py"
date -u
