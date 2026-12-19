#!/bin/bash
set -eu
umask 077
cd "$(dirname "$0")"
test "$(bash device.sh shell settings get global airplane_mode_on)" = 1
test "$(bash device.sh emu avd name |head -1| tr -d '\r')" = AndroidWorldAvd
date -u
bash device.sh shell 'pm disable-user --user 0 com.google.android.gms;input keyevent BACK; input keyevent HOME'
sleep 45
bash device.sh shell 'dumpsys window |grep -E "mCurrentFocus|mFocusedApp"; logcat -b events -d -s am_anr |tail -2'
bash awrun.sh onboard.py 'pro expense' contacts > private/onboard2.log 2>&1
bash awrun.sh technical.py > private/technical2.log 2>&1
