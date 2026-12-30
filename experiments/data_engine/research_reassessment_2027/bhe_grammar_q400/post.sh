#!/bin/bash
source "$(dirname "$0")/env.sh"
test -f "$O/production.json"
exec 8>"$P/post.lock"
flock -n 8
stamp=$(date -u +%Y%m%dT%H%M%S)-$$
exec > "$D/post-$stamp.log" 2>&1
echo "$(date -u) starting CPU verification"
"$QY" -Bu score_run.py
"$CY" -Bu analyze.py
"$CY" -Bu timings.py
"$CY" -Bu publish_local.py
"$CY" -Bu summary_stats.py
"$CY" -Bu verify_run.py
echo "$(date -u) CPU verification, analysis and graphics complete"
