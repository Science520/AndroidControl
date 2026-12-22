#!/bin/bash
set -eu
umask 077
cd "$(dirname "$0")"/..
export HF_HUB_DISABLE_PROGRESS_BARS=1
if [ "$1" = e ] || [ "$1" = g ];then
 export LD_PRELOAD="$(python -B -c 'import sys;print(sys.base_prefix)')/lib/libstdc++.so.6"
 exec bash cpu9.sh family9/backend.py "$1"
fi
exec bash offline9.sh family9/backend.py "$1"
