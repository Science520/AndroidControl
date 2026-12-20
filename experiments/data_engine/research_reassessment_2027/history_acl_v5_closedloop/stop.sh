#!/bin/bash
# Shutdown only the disposable AVD launched by boot.sh.
set -euo pipefail
cd "$(dirname "$0")"
d=$(cat private/current)
[[ "$d" == /tmp/ac5-isolated.* && -d "$d/home" && -O "$d" ]]
pid=$(tr -d '\000\n' <"$d/avd/AndroidWorldAvd.avd/hardware-qemu.ini.lock")
[[ "$pid" =~ ^[0-9]+$ && $(readlink "/proc/$pid/cwd") == "$d" ]]
grep -aq qemu "/proc/$pid/cmdline"
export HOME=$d/home ANDROID_USER_HOME=$d/home/.android
adb_bin=../history_acl_v5/private/sdk/platform-tools/adb
"$adb_bin" -P 15067 -s emulator-5576 emu avd name | tr -d '\r' | grep -x AndroidWorldAvd
"$adb_bin" -P 15067 -s emulator-5576 emu kill
