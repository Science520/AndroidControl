source "$(dirname "$0")/env.sh"
"$QY" -Bu templates.py >"$D/templates.log" 2>&1
"$QY" -Bu devices.py register
