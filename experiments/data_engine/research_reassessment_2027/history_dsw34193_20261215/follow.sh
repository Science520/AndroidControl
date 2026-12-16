#!/usr/bin/env bash
# Resume from the running pilot. No phase sharing, retries or partial results.
set -euo pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
N=experiments/data_engine/research_reassessment_2027/history_dsw34193_20261215
J=$N/private
S=$(cat "$J/session")
exec > "$J/follow.log" 2>&1
trap 'echo "$?" > "$J/follow.exit"' EXIT
echo "$(date -u) waiting for pilot wrapper + release"
while [[ ! -e "$J/pilot/driver.exit" ]]; do
  if ! tmux has-session -t "$S-pilot" 2>/dev/null; then
    sleep 2
    test -e "$J/pilot/driver.exit"
  fi
  sleep 5
done
validate_phase() {
    echo "$(date -u) validating $1"
    test "$(cat "$J/$1/driver.exit")" = 0
    python -Bu "$N/validate.py" "$1" | tee "$J/$1/validation.log"
    test -s "$J/$1.valid"
}
validate_phase pilot
echo "$(date -u) Full authorized after verified pilot"
bash "$N/phase.sh" full
validate_phase full
python -Bu - "$J" <<'PY'
import json,sys,time,os,hashlib
from pathlib import Path
j=Path(sys.argv[1])
def valid(k):
    x=json.loads((j/(k+'.valid')).read_text())
    assert x['scored']==hashlib.sha256((j.parent/(k+'_scores.json')).read_bytes()).hexdigest()
    return x
pilot=valid('pilot')
full=valid('full')
assert pilot['primary']=='R-U' and full['primary']=='Full-R'
assert not (j.parent.parent/'history_resume_20261215/outputs/confirm').exists()
decision='GO' if pilot['estimate']['sum']>0 else 'HOLD'
with (j/'confirm.gate.json').open('x') as f:
    json.dump(dict(at=time.time(),pilot=pilot,full=full,decision=decision,rule='two verified runs and strictly positive R minus U'),f,indent=2)
    f.flush()
    os.fsync(f.fileno())
with (j/'confirm.decision').open('x') as f:
    print(decision,file=f)
    f.flush()
    os.fsync(f.fileno())
print('recorded before any confirmation predictions',decision)
PY
if grep -qx GO "$J/confirm.decision"; then
    echo "$(date -u) confirmation start"
    bash "$N/phase.sh" confirm
    validate_phase confirm
fi
echo "$(date -u) phase sequence completed"
