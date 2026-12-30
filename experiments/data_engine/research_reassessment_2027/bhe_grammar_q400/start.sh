#!/bin/bash
source "$(dirname "$0")/env.sh"
test ! -e "$O/production.json"
"$H/.local/bin/tmux" -L bhe_q400 new-session -d -s "bhe-$BHE_RUN" -c "$B" -e BHE_RUN="$BHE_RUN" -e BHE_INFRA_REASON="${BHE_INFRA_REASON:-}" "bash ./launch.sh"
