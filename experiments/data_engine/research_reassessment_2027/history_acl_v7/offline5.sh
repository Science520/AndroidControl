#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
W=$PWD
cd ../../../..
exec bash "$W/../history_acl_v3/offline.sh" 3 "../history_acl_v7/$@"
