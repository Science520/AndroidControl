#!/bin/bash
# Owner-directed pause after B. No job-level intervention.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
exec >>private/panel-handoff.log 2>&1
until test -f private/b.settled; do
  if test -e private/driver.exit;then echo 'driver stopped before stage settlement';exit 1;fi
  sleep 1
done
date -u
touch private/STOP_AFTER_PHASE
echo "Stage B settled. Holding C for the approved Q amendment."
