#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export UV_CACHE_DIR="$PWD/.cache/uv"
export UV_PYTHON_INSTALL_DIR="$PWD/.python"
if command -v uv >/dev/null 2>&1; then
    ac_uv="$(command -v uv)"
else
    if [ ! -x .bootstrap/bin/uv ]; then
        python3 -m venv .bootstrap
        .bootstrap/bin/python -m pip install --no-cache-dir uv==0.9.9
    fi
    ac_uv="$PWD/.bootstrap/bin/uv"
fi
"$ac_uv" python install 3.12.12 --no-bin
"$ac_uv" sync --frozen --extra dev
if [ ! -f config.yaml ]; then cp config.example.yaml config.yaml; fi
.venv/bin/ac-annotate doctor --offline
