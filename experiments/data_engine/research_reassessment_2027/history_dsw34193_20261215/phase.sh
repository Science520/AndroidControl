#!/usr/bin/env bash
set -euo pipefail
umask 077
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
N=experiments/data_engine/research_reassessment_2027/history_dsw34193_20261215
H=experiments/data_engine/research_reassessment_2027/history_resume_20261215
J=$N/private
E=$J/site
V=$E/experiments/gui_factory/resource_manager/v5_selective
D=$E/experiments/data_engine/research_reassessment_2027/reassessment_20261215
PY=experiments/remote_a100/runtime/review-env/bin/python
phase=$1
case "$phase" in
pilot) ;;
full) test -s "$J/pilot.valid" ;;
confirm) test -s "$J/full.valid"; grep -qx 'GO' "$J/confirm.decision" ;;
*) exit 2;;
esac
a=$J/$phase
mkdir "$a"
exec > "$a/progress.log" 2>&1
trap 'echo $? > "$a/driver.exit"' EXIT
date -u
test -s "$J/commission.done"
sha256sum --quiet -c "$N/registration.sha256"
sha256sum --quiet -c "$N/node.sha256"
sha256sum --quiet -c "$H/manager.sha256"
(cd "$H" && sha256sum --quiet -c FREEZE.sha256)
test ! -e "$H/outputs/$phase"
test -z "${CUDA_VISIBLE_DEVICES+x}${NVIDIA_VISIBLE_DEVICES+x}${SELECTIVE_FAKE_DIR+x}${SELECTIVE_FAST+x}${SELECTIVE_GRACE+x}${PYTHONOPTIMIZE+x}${GUI_GPU_LEASE+x}"
"$PY" -Bu "$D/preflight.py" > "$a/before.log" 2>&1
python -B - "$J" <<'PY'
import sys,time,json,pathlib
j=pathlib.Path(sys.argv[1])
w=json.loads((j/'witness.jsonl').read_text().splitlines()[-1])
assert time.time()-w['at']<6 and w['age']<15 and w['supervisor'] and w['original']
assert all(g['ctx'] and g['sup'] and g['contexts']==1 and g['st'] not in ('T','t') and g['u']>0 for g in w['cards'])
PY
echo "$(date -u) invoking $phase"
set +e
APPROVED_HISTORY_PHASE="$phase" bash "$N/launch.sh" "$phase" 2>&1 | tee "$a/wrapper.log"
rcs=("${PIPESTATUS[@]}")
set -e
printf '%s\n' "${rcs[0]}" > "$a/wrapper.exit"
echo "$(date -u) wrapper return ${rcs[*]}"
lease=$(awk '$1=="v5" && $2=="lease" {print $3}' "$a/wrapper.log")
if [[ "$lease" == experiments/gui_factory/leases/history-"$phase"-* ]]; then
    echo "$lease" > "$a/lease"
    if [[ -e "$lease/restoration_report.json" ]]; then
        "$PY" -Bu "$V/selective.py" verify "$lease" > "$a/fresh.json" 2> "$a/fresh.err" || echo 'fresh verification failed'
    fi
fi
"$PY" -Bu "$D/preflight.py" > "$a/after.log" 2>&1
test -s "$a/fresh.json"
test "${rcs[*]}" = '0 0'
echo "$(date -u) verification commands completed"
