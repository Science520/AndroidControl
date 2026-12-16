#!/bin/bash
set -euo pipefail
umask 077
A=experiments/data_engine/research_reassessment_2027/history_transfer_20261216
J=$A/private
unset http_proxy https_proxy all_proxy HTTP_PROXY HTTPS_PROXY ALL_PROXY HF_TOKEN
export NO_PROXY='*' no_proxy='*' PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
exec >> "$J/direct-$1.log" 2>&1
trap 'echo $? > "$J/direct-$1.exit"' EXIT
date -u
sha256sum --quiet -c "$A/direct.sha256"
while ! test -s "$J/direct-start"; do sleep 1; done
for k in 1 2 3; do
    if python -Bu "$A/direct.py" "$1" "$2"; then exit 0; fi
    sleep 20
done
exit 1
