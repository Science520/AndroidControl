#!/bin/bash
source "$(dirname "$0")/env.sh"
while "$H/.local/bin/tmux" -L bhe_q400 has-session -t "=bhe-$BHE_RUN" 2>/dev/null; do
    "$QY" -Bu progress.py
    sleep 60
done
"$QY" -Bu progress.py
if [[ -e "$O/production.json" ]]; then
    bash post.sh
else
    echo "Flow exited before completion. Check supervisor receipts and logs."
    exit 1
fi
