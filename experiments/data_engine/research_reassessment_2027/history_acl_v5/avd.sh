#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
P=$PWD/private
export ANDROID_SDK_ROOT=$P/sdk ANDROID_HOME=$P/sdk ANDROID_AVD_HOME=$P/avd HOME=$P/awhome ANDROID_USER_HOME=$P/awhome/.android
export CUDA_VISIBLE_DEVICES='' ANDROID_ADB_SERVER_PORT=15037 ADB_SERVER_SOCKET=tcp:localhost:15037 ANDROID_SERIAL=emulator-5580
export PATH=$P/sdk/platform-tools:$P/sdk/emulator:$PATH
export LD_LIBRARY_PATH=$P/sdk/emulator/lib64:$P/sdk/emulator/lib64/qt/lib
export LIBGL_ALWAYS_SOFTWARE=1
mkdir -p "$ANDROID_USER_HOME"
if [ "$1" = check ];then
  adb version
  emulator -no-window -version || true
  emulator -list-avds
  emulator -accel-check || true
  emulator -no-window -help-accel || true
elif [ "$1" = boot ]; then
  python - <<'PY'
import socket
for p in (5580,5581):
 with socket.socket() as s:s.bind(('127.0.0.1',p))
PY
  export ANDROID_I_WANT_MY_TCG=yes
  env -u ADB_SERVER_SOCKET adb -L tcp:localhost:15037 start-server
  exec timeout -k 45s 14400s emulator -avd AndroidWorldAvd -port 5580 -grpc-use-jwt -no-window -no-snapshot -no-audio -no-boot-anim -no-metrics -accel off -gpu swiftshader_indirect -timezone UTC -dns-server 127.0.0.1 -http-proxy http://127.0.0.1:9 -feature -Vulkan
elif [ "$1" = state ];then
  adb -s emulator-5580 get-state
  adb -s emulator-5580 shell getprop sys.boot_completed
fi
