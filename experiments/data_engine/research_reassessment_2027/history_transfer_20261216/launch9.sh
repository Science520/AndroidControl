#!/bin/bash
set -euo pipefail
umask 077
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
R=experiments/data_engine/research_reassessment_2027
A=$R/history_transfer_20261216
J=$A/private
N=$R/history_dsw34193_20261215
E=$N/private/site
V=$E/experiments/gui_factory/resource_manager/v5_selective
D=$E/$R/reassessment_20261215
PY=experiments/remote_a100/runtime/review-env/bin/python
ph=$1
case "$ph" in dev|B9) ;; *) exit 2;; esac
test "$2" = "$ph"
for item in SELECTIVE_FAKE_DIR SELECTIVE_FAST SELECTIVE_GRACE PYTHONOPTIMIZE CUDA_VISIBLE_DEVICES NVIDIA_VISIBLE_DEVICES GUI_GPU_LEASE; do
    if [[ -v $item ]]; then echo "unexpected $item"; exit 2; fi
done
a=$J/$ph
mkdir "$a"
exec > "$a/wrapper.log" 2>&1
trap 'echo $? > "$a/driver.exit"' EXIT
date -u
sha256sum --quiet -c "$A/FREEZE.sha256"
if [[ "$ph" != A ]]; then sha256sum --quiet -c "$A/$ph.sha256"; fi
python -B -c "import sys;sys.path.insert(0,'$A');from design import check_old;check_old()"
"$PY" -Bu "$D/preflight.py" > "$a/before.log" 2>&1
python -Bu "$A/audit_gpu9.py" "$ph" pre
lease=experiments/gui_factory/leases/transfer-"$ph"-"$(date -u +%Y%m%dT%H%M%SZ)"-$$
printf 'v5 lease %s\n' "$lease"
echo "$lease" > "$a/lease"
set +e
"$PY" -Bu "$V/selective.py" run --directory "$lease" "$J/$ph.mm.spec"
rc=$?
echo "$rc" > "$a/v5.exit"
set -e
"$PY" -Bu "$V/selective.py" verify "$lease" > "$a/verify.json"
"$PY" -Bu "$D/preflight.py" > "$a/after.log" 2>&1
"$PY" -Bu "$V/selective.py" verify "$lease" > "$a/fresh.json"
python -Bu "$N/snapshot.py" > "$a/after.json"
python -Bu "$A/audit_gpu9.py" "$ph" post
test "$rc" = 0
date -u
