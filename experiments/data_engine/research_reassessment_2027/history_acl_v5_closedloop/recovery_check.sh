#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
exec 8>private/check.lock
flock -n 8 || { echo "Another reset check is active"; exit 1; }
d=$(cat private/current)
p=$(realpath ../history_acl_v5/private)
[[ "$d" == /tmp/ac5-isolated.* && -d "$d/home" && -O "$d" ]]
export HOME=$d/home ANDROID_USER_HOME=$d/home/.android ANDROID_AVD_HOME=$d/avd ANDROID_SDK_ROOT=$p/sdk
export ANDROID_SERIAL=emulator-5576 ANDROID_ADB_SERVER_PORT=15067 ADB_SERVER_SOCKET=tcp:localhost:15067
export LD_LIBRARY_PATH=$p/oslibs/usr/lib/x86_64-linux-gnu CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1
export PYTHONPATH=$p/.. TMPDIR=$d PATH=$p/sdk/platform-tools:$PATH
exec nice -n 15 "$p/aw311/bin/python" -Bu recovery_device.py "$@"
