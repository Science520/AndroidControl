#!/usr/bin/env bash
set -Eeuo pipefail
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
RUN_DIR=$(cat /tmp/ac_remote_run_path)
exec > >(tee -a "$RUN_DIR/logs/bootstrap.log") 2>&1
trap 'code=$?; date -u; echo "bootstrap exit=$code"; echo "$code" > "$RUN_DIR/bootstrap.exit"' EXIT
export CUDA_VISIBLE_DEVICES=""
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/src:$PWD/experiments/pilot_20"
echo "$(date -u +%FT%TZ) stage=environment_snapshot"
{ hostname; pwd; uname -a; cat /etc/os-release; id; nvidia-smi; nvidia-smi -L; df -h .; free -h; command -v quota || true; command -v squeue || true; command -v qstat || true; command -v tmux; tmux ls; python --version; } > "$RUN_DIR/evidence/environment_initial.txt" 2>&1
echo "$(date -u +%FT%TZ) stage=create_isolated_bootstrap"
python -m venv experiments/remote_a100/runtime/bootstrap
experiments/remote_a100/runtime/bootstrap/bin/python -m pip install --disable-pip-version-check uv==0.9.8
export UV_CACHE_DIR="$PWD/experiments/remote_a100/runtime/uv-cache"
export UV_PYTHON_INSTALL_DIR="$PWD/experiments/remote_a100/runtime/python"
UV="$PWD/experiments/remote_a100/runtime/bootstrap/bin/uv"
echo "$(date -u +%FT%TZ) stage=linux_python_3_12"
"$UV" python install 3.12.12
"$UV" venv --python 3.12.12 experiments/remote_a100/runtime/review-env
"$UV" pip install --python experiments/remote_a100/runtime/review-env/bin/python 'label-studio==1.23.2' 'label-studio-sdk==2.1.2' 'protobuf==6.33.5' 'google-crc32c==1.8.0' 'Pillow==12.3.0' 'PyYAML==6.0.3' 'jsonschema==4.26.0' 'pytest==9.0.2'
echo "$(date -u +%FT%TZ) stage=baseline_tests_original_code"
experiments/remote_a100/runtime/review-env/bin/python -B -m pytest -q tests experiments/pilot_20/tests -o cache_dir="$RUN_DIR/pytest_baseline_cache"
"$UV" pip freeze --python experiments/remote_a100/runtime/review-env/bin/python > "$RUN_DIR/review-environment.freeze.txt"
echo "$(date -u +%FT%TZ) stage=baseline_tests_passed"
