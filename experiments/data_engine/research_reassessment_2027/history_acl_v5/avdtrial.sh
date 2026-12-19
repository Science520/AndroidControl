#!/bin/bash
set -u
umask 077
cd "$(dirname "$0")"
function check_screen() {
 timeout 125 bash device.sh shell 'dumpsys window | grep -E "mCurrentFocus|mFocusedApp";getprop sys.boot_completed; settings get global airplane_mode_on'
}
for component in com.google.android.contacts/com.android.contacts.activities.PeopleActivity com.arduia.expense/com.arduia.expense.ui.MainActivity; do
 tag=${component%/*}
 date -u
 timeout 130 bash device.sh shell 'input keyevent BACK;input keyevent HOME'
 timeout 180 bash device.sh shell am start -W -n "$component"
 sleep 50
 check_screen
 timeout 130 bash device.sh shell "uiautomator dump /sdcard/$tag.xml"
 timeout 65 bash device.sh exec-out cat "/sdcard/$tag.xml" >"private/$tag.xml"
 timeout 100 bash device.sh exec-out screencap -p >"private/$tag.png"
 check_screen
 date -u
done
