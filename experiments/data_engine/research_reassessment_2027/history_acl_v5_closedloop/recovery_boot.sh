#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
P=$(realpath ../history_acl_v5/private)
mkdir -p private
exec 9>private/boot.lock
flock -n 9 || { echo "A disposable clone is already active"; exit 1; }
stamp=$PWD/private/current
D=$(mktemp -d /tmp/ac5-isolated.XXXXXXXX)
export HOME=$D/home ANDROID_AVD_HOME=$D/avd ANDROID_SDK_ROOT=$P/sdk ANDROID_HOME=$P/sdk
export ANDROID_USER_HOME=$HOME/.android ANDROID_ADB_SERVER_PORT=15067 ANDROID_SERIAL=emulator-5576
export PATH=$P/sdk/platform-tools:$P/sdk/emulator:$PATH
export CUDA_VISIBLE_DEVICES='' LIBGL_ALWAYS_SOFTWARE=1 ANDROID_I_WANT_MY_TCG=yes
export LD_LIBRARY_PATH=$P/sdk/emulator/lib64:$P/sdk/emulator/lib64/qt/lib
export TMPDIR=$D
mkdir -p "$ANDROID_USER_HOME" "$D/avd"
cd "$D"
ulimit -c 0
python3 - <<'PY'
import socket
for port in (15067,5576,5577):
 with socket.socket() as s:s.bind(('127.0.0.1',port))
PY
date -u
cp -a --sparse=always "$P"/avd/AndroidWorldAvd.avd avd/
sed "s@^path=.*@path=$D/avd/AndroidWorldAvd.avd@" "$P"/avd/AndroidWorldAvd.ini > avd/AndroidWorldAvd.ini
echo "isolated clone $D"
echo "$D" > "$stamp"
adb -L tcp:localhost:15067 start-server
trap 'adb -P 15067 kill-server' EXIT
timeout -k 30s 43200s emulator -avd AndroidWorldAvd -port 5576 -grpc-use-jwt -no-window -no-snapshot -no-audio -no-boot-anim -no-metrics -cores 2 -accel off -gpu swiftshader_indirect -timezone UTC -dns-server 127.0.0.1 -http-proxy http://127.0.0.1:9 -feature -Vulkan
