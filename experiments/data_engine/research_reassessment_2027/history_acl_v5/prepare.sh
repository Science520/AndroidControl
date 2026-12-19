#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
W=$PWD
cd ../../../..
m=3
if [ "$1" = q ]; then m=9; fi
bash "$W/../history_acl_v3/offline.sh" "$m" ../history_acl_v5/prepare5.py "$1" > "$W/private/prep$1.log" 2>&1
