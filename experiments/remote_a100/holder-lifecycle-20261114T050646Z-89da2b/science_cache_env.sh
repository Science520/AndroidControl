# Source only for future authorized AndroidControl jobs; this does not launch work.
AC_RUNTIME_ROOT=/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/runtime
export HF_HOME="$AC_RUNTIME_ROOT/cache/huggingface"
export HF_HUB_CACHE="$AC_RUNTIME_ROOT/cache/huggingface/hub"
export XDG_CACHE_HOME="$AC_RUNTIME_ROOT/cache/xdg"
export UV_CACHE_DIR="$AC_RUNTIME_ROOT/cache/uv"
export PIP_CACHE_DIR="$AC_RUNTIME_ROOT/cache/pip"
export TORCH_HOME="$AC_RUNTIME_ROOT/cache/torch"
export PYTHONPYCACHEPREFIX="$AC_RUNTIME_ROOT/cache/pycache"
export TMPDIR="$AC_RUNTIME_ROOT/tmp"
mkdir -p "$HF_HOME" "$HF_HUB_CACHE" "$XDG_CACHE_HOME" "$UV_CACHE_DIR" "$PIP_CACHE_DIR" "$TORCH_HOME" "$PYTHONPYCACHEPREFIX" "$TMPDIR"
