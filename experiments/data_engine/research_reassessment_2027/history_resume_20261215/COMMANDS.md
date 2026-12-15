# Reproduction and gated launch commands
[Decision](DECISION.md) · [Plan and decision gates](PLAN.md) · [CPU test record](cpu_tests.txt)

## CPU only

Run from the AndroidControl repository root in this workspace. The audit used Python 3.13.9, NumPy 2.3.5 and Matplotlib 3.10.6. The local processor environment has its own [recorded versions](compatibility.json). Leave assertions enabled. The original companion was unavailable. These commands use the supplied independent implementation. Existing JSON outputs must match byte for byte. Private material is excluded from version control.

```bash
set -euo pipefail
umask 077
H=experiments/data_engine/research_reassessment_2027/history_resume_20261215
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
export CUDA_VISIBLE_DEVICES=""
git rev-parse HEAD
git diff --name-only 90a8dd3e96ef2f134b093667037449efef8d6e42
python -B "$H/audit.py" --summary
python -B "$H/audit.py" --self-test
python -B "$H/audit.py" --repo "$PWD"
python -B "$H/blind.py"
python -B "$H/checks.py"
python -B "$H/replicate.py"
python -B "$H/support.py"
(
  export PYTHONPATH=experiments/gui_factory/learning-20261117-v2/deps
  PY=experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python
  "$PY" -Bu "$H/compat.py"
)
python -B "$H/experiment.py" build
python -B "$H/experiment.py" verify pilot
python -B "$H/experiment.py" verify confirm
python -B "$H/test_cpu.py" | diff -u "$H/cpu_tests.txt" -
bash -n "$H/launch.sh"
sha256sum --quiet -c "$H/manager.sha256"
(cd "$H" && sha256sum --quiet -c FREEZE.sha256)
```

The CPU processor reads local tokenizer and image-processing files. Weight files are hashed as bytes only. The pilot replay in the test substitutes archived D/N outputs for R/U to exercise the arithmetic. The confirmation test uses synthetic predictions. Neither produces experimental results. The original blind judgments stay fixed when reviewing the generated sample again. Rebuilding the figure is optional. Use a temporary directory to preserve the frozen copies.

```bash
H=experiments/data_engine/research_reassessment_2027/history_resume_20261215
FIG=$(mktemp -d)
cp "$H/figure.py" "$H/aggregate.json" "$FIG/"
python -B "$FIG/figure.py"
printf '%s\n' "$FIG"
```

## Future GPU execution only after explicit phase approval

**No GPU commands were run for this study.** Use a fresh shell from the repository root on the registered host. Each block is a separate future decision. The environment variable selects the phase and conveys no permission by itself. No worker may be run directly. A missing or mismatched registered profile, GPU UUID ordering, live holder identity, hash, ledger or output check stops the run. Current host readiness has not been tested in this CPU pass.

**Pilot** requires approval for 3,318 generations.

```bash
H=experiments/data_engine/research_reassessment_2027/history_resume_20261215
APPROVED_HISTORY_PHASE=pilot bash "$H/launch.sh" pilot
```

**Full prefix** requires a completed pilot and separate approval for 1,659 generations. Use this for the residual history estimate.

```bash
H=experiments/data_engine/research_reassessment_2027/history_resume_20261215
APPROVED_HISTORY_PHASE=full bash "$H/launch.sh" full
```

**Recent three** is an optional wording sensitivity after a completed pilot, with separate approval for 1,659 generations.

```bash
H=experiments/data_engine/research_reassessment_2027/history_resume_20261215
APPROVED_HISTORY_PHASE=detail bash "$H/launch.sh" detail
```

**Independent B confirmation** requires review of the pilot against the frozen plan and separate approval for 30,000 generations.

```bash
H=experiments/data_engine/research_reassessment_2027/history_resume_20261215
APPROVED_HISTORY_PHASE=confirm bash "$H/launch.sh" confirm
```

[launch.sh](launch.sh) verifies local and manager hashes, adapter and base files, input images and the registered [preflight](../reassessment_20261215/preflight.py). Only the [selective v5 manager](../../../gui_factory/resource_manager/v5_selective/selective.py) may lend devices. It records the lease, assigns the UUID in each child environment, suspends only assigned holder workers and leaves unused workers computing. Each spec requests at most three concurrent 40 GiB jobs, one per seed. The worker rejects a simulated backend, wrong controller or spec digest, wrong job, non-allowed UUID, multiple visible devices or different package versions. No changes to the holder registry or manual holder commands are part of this procedure.

On normal exit or a trapped failure with a lease, check v5 verification, zero outstanding suspensions, matched resume receipts, unchanged parent, the v3 inspection and no anomalies. The v5 watchdog is the independent recovery path. A failed verification blocks scoring. Preserve the printed lease directory, restoration report and verification JSON for investigation. A job failure also blocks scoring. Never overwrite an incomplete run. The wrapper scores after successful restoration and writes `outputs/<phase>/scores.json`. The pilot also creates a private blinded review packet. These live paths have not been exercised here.

Using the [earlier measured latency range](../reassessment_20261215/REASSESSMENT.md) of 0.94–1.45 seconds per generation, the pilot projects to 0.87–1.34 GPU-hours, about 17–27 minutes with ideal three-way parallelism. Each additional log arm costs about 0.43–0.67 GPU-hours. Confirmation projects to 7.83–12.08 GPU-hours. Add load, hashing, preprocessing, queue and restoration overhead. These estimates apply only to B. There is no approved download, training run or second-model launcher.
