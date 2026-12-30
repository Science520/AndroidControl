#!/bin/bash
source "$(dirname "$0")/env.sh"
test ! -e "$O/production.json"
log="$D/flow-$(date -u +%Y%m%dT%H%M%S)-$$.log"
exec "$QY" -Bu execute.py >> "$log" 2>&1
