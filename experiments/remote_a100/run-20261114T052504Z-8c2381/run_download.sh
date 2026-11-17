#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN="$PWD/experiments/remote_a100/run-20261114T052504Z-8c2381"
source "$PWD/experiments/remote_a100/holder-lifecycle-20261114T050646Z-89da2b/science_cache_env.sh"
export CUDA_VISIBLE_DEVICES=""
export HF_HUB_DISABLE_XET=1
export HF_HUB_DISABLE_IMPLICIT_TOKEN=1
export HF_HUB_DISABLE_PROGRESS_BARS=1
export HF_HUB_DOWNLOAD_TIMEOUT=60
export HF_HUB_ETAG_TIMEOUT=30
exec > >(tee -a "$RUN/logs/download.log") 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$RUN/download.exit"; date -u +%FT%TZ > "$RUN/finished_at.txt"' EXIT
printf '%s\n' "$$" > "$RUN/runner.pid"
printf 'run=%s pid=%s started=%s\n' "$RUN" "$$" "$(date -u +%FT%TZ)"
python -B -m pytest -q experiments/remote_a100/tests/test_download_models.py -p no:cacheprovider --basetemp="$RUN/test_tmp"
printf '%s\n' 0 > "$RUN/tests.exit"
python -u -B "$RUN/storage_checks.py"
python -u -B experiments/remote_a100/scripts/download_models.py --models "$RUN/qwen3b.pinned.yaml" --destination "$PWD/experiments/remote_a100/runtime/models" --run "$RUN/attempts" --allow-unknown-quota
