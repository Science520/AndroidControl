# Verification record

Run from the original AndroidControl root. The CPU scripts and raw telemetry are private to this checkout. The scripts scope their CUDA masks to subprocesses. Preserve the original logs on reruns. The following commands inspect the current state and verify the frozen files.

```bash
umask 077
R=experiments/data_engine/research_reassessment_2027
H=$R/history_resume_20261215
O=$R/history_execution_20261215
P=$O/private
D=$R/reassessment_20261215
V=experiments/gui_factory/resource_manager/v5_selective
PY=experiments/remote_a100/runtime/review-env/bin/python
git rev-parse HEAD
git diff --name-only e9ceb11 -- "$R" "$V" "$V/../v3"
(cd "$H" && sha256sum --quiet -c FREEZE.sha256)
sha256sum --quiet -c "$H/manager.sha256"
(cd "$O" && sha256sum --quiet -c SHA256SUMS)
diff -u "$H/cpu_tests.txt" "$P/tests.log"
tmux has-session -t "$(cat "$P/watch.session")"
tail -12 "$P/watch.log"
```

The private CPU sessions executed the commands below. The first two scripts run local tests and asset verification, then archive reproduction respectively. The observer refuses to overwrite its record. The last command is the read-only preflight that returned 1 twice. Its unmasked output must remain private.

```bash
bash "$P/checks.sh"
bash "$P/audit.sh"
python -Bu "$O/observe.py"
python -B "$O/tables.py"
"$PY" -Bu "$D/preflight.py"
```

The independent read-only monitoring session runs the private watch.py with Python -Bu. A file lock prevents duplicate monitoring. The local Codex app-server uses the connected Gmail tools without model turns. No credentials are stored by the watcher. Logs are in private/watch.log. Its changing contents and lock are excluded from the static hashes. The first check is recorded separately.

No study wrapper was invoked. The [frozen launch commands](../history_resume_20261215/COMMANDS.md) require the registered UUIDs and healthy original ECHO workers. The approved order is pilot, Full after successful scoring and verified restoration, then confirm only after both clean runs and a recorded positive pilot estimate. Skip detail. Do not restart a partial phase or merge attempts.
