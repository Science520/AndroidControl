#!/bin/bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN=/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/qwen-env-20261114T075906Z
source experiments/remote_a100/holder-lifecycle-20261114T050646Z-89da2b/science_cache_env.sh
export CUDA_VISIBLE_DEVICES=""
export UV_LINK_MODE=copy
exec > >(tee -a "$RUN/logs/install.log") 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$RUN/install.exit"' EXIT
printf 'run=%s pid=%s started=%s\n' "$RUN" "$$" "$(date -u +%FT%TZ)"
printf '%s\n' "$$" > "$RUN/install.pid"
UV="$PWD/experiments/remote_a100/runtime/bootstrap/bin/uv"
"$UV" venv --python "$PWD/experiments/remote_a100/runtime/python/cpython-3.12.12-linux-x86_64-gnu/bin/python3.12" "$RUN/venv"
printf 'Installing pinned CUDA-capable libraries; CUDA disabled at %s\n' "$(date -u +%FT%TZ)"
"$UV" pip install --python "$RUN/venv/bin/python" torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124
"$UV" pip install --python "$RUN/venv/bin/python" transformers==4.51.3 accelerate==1.6.0 qwen-vl-utils==0.0.11 Pillow==11.2.1 numpy==2.2.5 pytest==8.3.5 PyYAML==6.0.2
"$UV" pip check --python "$RUN/venv/bin/python"
"$UV" pip freeze --python "$RUN/venv/bin/python" > "$RUN/dependency_lock.txt"
printf 'Environment install complete at %s\n' "$(date -u +%FT%TZ)"
