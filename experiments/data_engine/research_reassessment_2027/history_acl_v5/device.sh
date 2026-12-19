#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
P=$PWD/private
export ANDROID_SDK_ROOT=$P/sdk ANDROID_HOME=$P/sdk ANDROID_AVD_HOME=$P/avd HOME=$P/awhome ANDROID_USER_HOME=$P/awhome/.android
export CUDA_VISIBLE_DEVICES='' ANDROID_ADB_SERVER_PORT=15037 ADB_SERVER_SOCKET=tcp:localhost:15037 ANDROID_SERIAL=emulator-5580
export PATH=$P/sdk/platform-tools:$PATH
grep -q '1080x2400' "$P/boot3.log"
test ! -f "$P/boot3.exit"
test "$(adb -s emulator-5580 shell getprop ro.kernel.qemu | tr -d '\r')" = 1
test "$(adb -s emulator-5580 shell getprop ro.build.version.sdk | tr -d '\r')" = 33
exec adb -s emulator-5580 "$@"
