source "$(dirname "$0")/env.sh"
exec >>"$D/flow.log" 2>&1
trap 'echo "$(date -u) exit $?"' EXIT
"$QY" -Bu execute.py
"$QY" -Bu score_run.py
"$CY" -Bu analyze.py
