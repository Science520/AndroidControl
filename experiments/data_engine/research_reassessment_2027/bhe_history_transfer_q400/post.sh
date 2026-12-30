source "$(dirname "$0")/env.sh"
test -f "$O/analysis.json"
export MPLCONFIGDIR="$D/mpl"
"$CY" -Bu runtime.py
"$CY" -Bu verify.py --private
"$QY" -Bu check_scores.py
"$CY" -Bu plot.py
