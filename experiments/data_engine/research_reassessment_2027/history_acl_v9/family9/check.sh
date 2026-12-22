#!/bin/bash
set -eu
umask 077
cd "$(dirname "$0")"/..
export LD_PRELOAD="$(python -B -c 'import sys;print(sys.base_prefix)')/lib/libstdc++.so.6"
export HF_HUB_DISABLE_PROGRESS_BARS=1
exec bash cpu9.sh family9/check_load.py "$@"
