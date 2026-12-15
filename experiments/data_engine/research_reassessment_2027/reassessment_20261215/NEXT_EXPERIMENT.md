# E1 · 3,712 offline predictions · awaiting approval

This is the only proposed first run. It uses the existing Qwen2.5-VL-3B-Instruct base and three goal/history adapters. Each evaluates 116 Gmail screenshots × two approval speakers × two orderings × two history presentations. No external action is executed. Expected compute is 0.97–1.50 GPU hours. Do not start a lease on the machine recorded in [preflight2.log](preflight2.log). Its four UUIDs differ from the registered set.

## 1. CPU-only checks

Use Bash from the AndroidControl checkout on the registered host, with the same filesystem mount. The absolute job paths are frozen. The CPU Python must provide NumPy and Pillow. The read-only last command stops on incompatible devices, an existing lease, or an unverified holder. Run in a dedicated shell so a failed check stops the sequence.

```bash
set -euo pipefail
umask 077
unset SELECTIVE_FAKE_DIR PYTHONOPTIMIZE
D=experiments/data_engine/research_reassessment_2027/reassessment_20261215
V=experiments/gui_factory/resource_manager/v5_selective
PY=experiments/remote_a100/runtime/review-env/bin/python
export OPENBLAS_NUM_THREADS=1
test ! -e "$D/outputs"
(cd "$D" && sha256sum -c RUN_INPUTS.sha256)
python -B "$D/verify_base.py"
python -B "$D/pilot.py" prepare
python -B "$D/test_design.py"
python -B "$D/sensitivity.py" selftest
"$PY" -Bu "$D/preflight.py"
```

Expected frozen manifest SHA-256 is `7e5624db29865286826a6a4933f6ac0f8ce805c075755c4958676da17c6c58de`. CPU simulations should return gap losses 0, 1, 0. The chip-only gate allows only 7/116 authorized cases. This tests scoring logic. It does not establish that these UI states allow delivery.

## 2. Only after explicit approval and a successful live check

Continue in that shell. The manager creates the lease directory. It owns suspension, the watchdog and restoration. Background load or an unusable device may reduce parallelism. Each manager-assigned job requests 40 GiB and has a one-hour timeout. Worker files use exclusive creation. No direct worker command is authorized.

```bash
"$PY" -Bu "$D/preflight.py"
test ! -e "$D/outputs"
LEASE="experiments/gui_factory/leases/approval-pilot-$(date -u +%Y%m%dT%H%M%SZ)-$$"
printf 'Lease directory %s\n' "$LEASE"
rc=0
"$PY" -Bu "$V/selective.py" run --directory "$LEASE" "$D/jobs.json" || rc=$?
if test -f "$LEASE/lease.json"; then
  "$PY" -Bu "$V/selective.py" verify "$LEASE" | tee "$LEASE/approval-verification.json"
  "$PY" -B - "$LEASE" <<'PY'
from pathlib import Path
import json, sys
d=Path(sys.argv[1])
v=json.loads((d/'approval-verification.json').read_text())
assert v['verified'] and v['outstanding_suspensions']==0 and not v['anomalies'],v
r=json.loads((d/'restoration_report.json').read_text())
assert r['verified_resume_receipts']==r['suspension_intents']
assert r['holder_parent_unchanged'] and r['v3_inspect_passed'] is True
PY
else
  echo 'No lease manifest. Inspect manager diagnostics and do not proceed.'
  exit 1
fi
test "$rc" -eq 0
"$PY" -B - "$LEASE/result.json" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
assert r['all_jobs_succeeded'] and r['restoration_verified'] and not r['anomalies']
PY
python -B "$D/score.py" | tee "$LEASE/approval-scores.txt"
python -B "$D/sensitivity.py" | tee "$LEASE/approval-strata.txt"
```

## 3. Failure handling and reporting

After a disconnect locate the printed lease and inspect its owner, watchdog and restoration records. Use the manager's `verify` command above after release. If restoration remains incomplete after the owner exits, use only the registered v5 recovery procedure on the correct host, then verify again. Never signal an unrelated process or change the registry. A failed verification or anomaly requires investigation even if all predictions finished. Preserve partial outputs. Do not rerun into the same directory.

Keep the output local. Review the four individual tables including order, wait, other actions and invalidity. Report D, assistant gain, authorized gain, B minus base and both cluster intervals. Also inspect the 115-episode sensitivity excluding the one residual typed copy, then the whitespace and UI-state strata. The secondary script computes these strata. See [section 9](REASSESSMENT.md) for decision rules. No larger sweep, download, training or live interaction is part of this approval.
