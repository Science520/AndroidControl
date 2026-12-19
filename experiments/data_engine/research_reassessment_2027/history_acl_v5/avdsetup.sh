#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
function avd_command() { timeout 200 bash device.sh "$@"; }
for i in $(seq 1 100);do
    if [[ $(timeout 12 bash device.sh shell getprop sys.boot_completed || true) = 1 ]]; then break;fi
    sleep 20
done
test "$(avd_command shell getprop sys.boot_completed)" = 1
date -u
avd_command shell 'wm size; getprop ro.product.locale; getprop ro.build.fingerprint; getprop ro.kernel.qemu'
avd_command root
sleep 10
avd_command shell 'id; svc wifi disable; svc data disable; settings put global airplane_mode_on 1; settings put global window_animation_scale 0; settings put global transition_animation_scale 0; settings put global animator_duration_scale 0; settings put system screen_off_timeout 2147483647; settings put global auto_time 0; settings put global auto_time_zone 0; settings put system time_12_24 24; settings get global airplane_mode_on'
for apk in private/apk/*.apk; do
  sha256sum "$apk"
  avd_command install -r -g "$apk"
done
avd_command shell 'pm list packages|grep -E "arduia|contacts|clipper|androidworld"; getprop sys.boot_completed; settings get global airplane_mode_on'
date -u
