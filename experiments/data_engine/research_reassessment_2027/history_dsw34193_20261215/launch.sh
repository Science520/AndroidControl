#!/usr/bin/env bash
# Future approved execution only. Never directly invoke a worker.
set -euo pipefail
umask 077
H=experiments/data_engine/research_reassessment_2027/history_resume_20261215
D=experiments/data_engine/research_reassessment_2027/history_dsw34193_20261215/private/site/experiments/data_engine/research_reassessment_2027/reassessment_20261215
V=experiments/data_engine/research_reassessment_2027/history_dsw34193_20261215/private/site/experiments/gui_factory/resource_manager/v5_selective
PY=experiments/remote_a100/runtime/review-env/bin/python
phase=${1:?pilot, detail, full or confirm}
case "$phase" in pilot|full|detail|confirm) ;; *) exit 2 ;; esac
test "${APPROVED_HISTORY_PHASE:-}" = "$phase"
test -z "${SELECTIVE_FAKE_DIR:-}"
test -z "${SELECTIVE_FAST:-}"
test -z "${SELECTIVE_GRACE:-}"
test -z "${PYTHONOPTIMIZE:-}"
export OPENBLAS_NUM_THREADS=1
test ! -e "$H/outputs/$phase"
if [[ "$phase" != pilot ]]; then test -s "$H/outputs/pilot/scores.json"; fi
(cd "$H" && sha256sum --quiet -c FREEZE.sha256)
sha256sum --quiet -c "$H/manager.sha256"
sha256sum --quiet -c "experiments/data_engine/research_reassessment_2027/history_dsw34193_20261215/node.sha256"
python -Bu "$H/experiment.py" verify "$phase"
"$PY" -Bu "$D/preflight.py"
lease=experiments/gui_factory/leases/history-"$phase"-"$(date -u +%Y%m%dT%H%M%SZ)"-$$
printf 'v5 lease %s\n' "$lease"
verify_restoration() {
    test -s "$lease/lease.json" || return 1
    "$PY" -Bu "$V/selective.py" verify "$lease" | tee "$lease/history-verification.json" || return 1
    "$PY" -B - "$lease" <<'PY'
from pathlib import Path
import json, sys
d=Path(sys.argv[1])
v=json.loads((d/'history-verification.json').read_text())
r=json.loads((d/'restoration_report.json').read_text())
assert v['verified'] and v['outstanding_suspensions']==0 and not v['anomalies']
assert r['verified_resume_receipts']==r['suspension_intents']
assert r['holder_parent_unchanged'] and r['v3_inspect_passed'] is True
PY
}
finish() {
    local code=$?
    trap - EXIT
    if test -f "$lease/lease.json"; then
        if ! verify_restoration; then
            printf 'Restoration not verified. Inspect v5 watchdog and lease %s\n' "$lease" >&2
            exit 75
        fi
    fi
    exit "$code"
}
trap finish EXIT
"$PY" -Bu "$V/selective.py" run --directory "$lease" "$H/private/${phase}_jobs.json"
verify_restoration
trap - EXIT
"$PY" -B - "$lease/result.json" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
assert r['all_jobs_succeeded'] and r['restoration_verified'] and not r['anomalies']
PY
python -Bu "$H/score.py" "$phase"

