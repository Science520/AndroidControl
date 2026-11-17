#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN="$PWD/experiments/remote_a100/qwen-env-20261114T075906Z"
source experiments/remote_a100/holder-lifecycle-20261114T050646Z-89da2b/science_cache_env.sh
export CUDA_VISIBLE_DEVICES=""
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export PYTHONPATH="$RUN:$PWD/src:$PWD/experiments/pilot_20"
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
exec > >(tee -a "$RUN/logs/cpu_validation.log") 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$RUN/cpu_validation.exit"' EXIT
printf 'run=%s pid=%s started=%s\n' "$RUN" "$$" "$(date -u +%FT%TZ)"
while ! test -f "$RUN/install.exit"; do printf 'Waiting for installation %s\n' "$(date -u +%FT%TZ)"; sleep 30; done
test "$(cat "$RUN/install.exit")" = 0
"$RUN/venv/bin/python" -u -B "$RUN/cpu_validate.py"
"$RUN/venv/bin/python" -B -m pytest -q "$RUN/test_qwen_adapter.py" experiments/pilot_20/tests/test_protocol.py -p no:cacheprovider --basetemp "$RUN/test_tmp"
experiments/remote_a100/runtime/review-env/bin/python -B -m pytest -q experiments/pilot_20/tests/test_dataset.py -p no:cacheprovider --basetemp "$RUN/collector_test_tmp"
printf 'All CPU checks passed %s\n' "$(date -u +%FT%TZ)"
