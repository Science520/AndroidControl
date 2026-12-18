# When Past Actions Look Like Answers

[Paper](paper/main.pdf) · [Chinese decision](DECISION.md) · [Report](REPORT.md) · [Anonymous evidence archive](anonymous.zip) · [Audit](GPU_AUDIT.md)

This is the local v4 research workspace. Do not upload the workspace. The isolated archive is the distribution candidate, pending human review of rights and anonymity. The previously existing [short draft](../history_acl_v3/paper/main.pdf) remains unchanged.

## Verify the package

Run the following from this directory in the original server Python environment. No GPU is used. The local Tectonic cache must still be present.

    sha256sum -c FINAL.sha256 --quiet
    export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
    WORK=$(mktemp -d)
    unzip -q anonymous.zip -d "$WORK"
    HERE=$PWD
    (cd "$WORK" && sha256sum -c SHA256SUMS --quiet && python -B verify_public.py && python -B publish4.py)
    (cd "$WORK/paper" && XDG_CACHE_HOME="$HERE/private/tex/cache" "$HERE/private/tex/tectonic" --only-cached --keep-logs --keep-intermediates main.tex)

[VERIFY.md](VERIFY.md) explains the estimands and package boundary. Clean build, rendered-page comparison, hash and metadata checks are recorded in package_check.json and paper_check.json. Do not expect byte-identical PDF timestamps. The private directory is ignored. LEDGER.csv contains row-level references to aggregate tables, hashes, sample sizes and interval fields. The packaged ledger includes only packaged evidence. No person-level or trajectory-level examples are distributed.

## Restricted local checks

Use only the authorized research checkout and existing private artifacts. In a shell with the server Python and tmux on PATH, these are read-only with respect to model results. Do not restart dispatch or run old experiments. Original training and evaluation seals capture the first two lines of DECISIONS.jsonl. Verify this prefix separately from subsequent append-only entries.

    W=$PWD
    R=$(git rev-parse --show-toplevel)
    V=$(dirname "$W")/history_acl_v3
    (cd "$R" && bash "$V/offline.sh" 3 ../history_acl_v4/replay.py)
    (cd "$R" && bash "$V/offline.sh" 3 ../history_acl_v4/audit_labels.py)
    python -B verify_public.py
    cat private/status.json

The archived reader checks generated IDs and compares to the old metrics, with no writes there. The second evaluator verifies equality with the existing local second.json. The locked driver completed all leases and response scoring before a CPU table association failed. The preserved failure is described in INCIDENT.md. Do not run the original route to regenerate tables. The corrected linked results include the separately generated paraphrase. The other tables were preserved byte for byte. Archived and supplementary data are organized by archive4.py, estimates.py, analyze4.py, repair4.py, sensitivity4.py and support4.py.

## Operational record

The active study used the direct tmux mode. It did not invoke an outer Codex process. The flow session handled leasing and heartbeat. The route session made deterministic gate decisions. The witness session observed per-card identities. No continuing automation or retry is needed at terminal status. The original six-hour service and registered holder process remain managed by their owner. Cost totals span all v4 attempts. See FORECAST, ACCESS, IDEAS, LOCK, TRAIN_LOCK, EVAL_LOCK and DECISIONS. The prepared 414 calibration schedule was never executed.
