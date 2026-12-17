# Does Action History Help?

The [research decision](REPORT.md), [anonymous draft](paper/main.pdf), [critical review](REVIEW.md), [claim ledger](LEDGER.csv) and [device audit](GPU_AUDIT.md) are the starting points. All paths here are relative to this study unless stated otherwise. Nothing was submitted or published.

## Reading the evidence

1. [Sources](PRIOR_ART.csv), [scope](SEARCH.md), [hypotheses](IDEAS.md) and [decisions](DECISIONS.jsonl) distinguish existing findings, the original compact pilot and the exploratory whitespace challenge. The two pilots use the same 68 C histories.
2. [Lock](LOCK.md), [strata](STRATA.md), [confirmed manifest](confirmation_freeze.json) and [precision](precision.json) identify the planned tests. The manifest timestamp is the local freeze time, not a public registration.
3. The letters A and C denote earlier studies. E is the only independent sign test. O is a domain transfer and G uses the same E episodes with two goal-only fits. M is the conditional E subset. P1 and P2 are exploratory. In each effects file, group all gives the fixed-policy average, seed rows use a single fit and other groups are exploratory. Counts positive, negative and ties refer to individual policy comparisons. The bootstrap uses whole episodes. Blank estimates in empty strata indicate no support.
4. Each arms file contains counts of unique-key declared matches A, valid type matches V, strict matches Y, invalid I and valid errors W. AV and VY are the two nested losses. The paired files use after minus before. The transitions files show each of nine cells for every pair. The probe files give natural-log differences. NC is a signed absent-query change. Mass files use probabilities after the common token prefix. Joint applied to O or G in verdict.json is just a mechanical diagnostic. The joint decision applies only to E.
5. LEDGER.csv maps claims to SHA-256, one-based CSV lines (header is line 1) or JSON pointers, units and analysis commands. Effects columns est, lo, hi, adjlo and adjhi are estimates and two-sided 95% and 97.5% bounds. SD is across episode averages. Multiple fields of one row share a locator. The paired arm-level tables suffice for totals. Within-episode dependence and bootstrap draws require authorized individual data.

## Aggregate-only checks

From the study directory or extracted evidence folder, use Python 3 with the standard library for counts. Plotting additionally uses Matplotlib. Build with Tectonic or a standard TeX Live installation with latexmk. The official review style and bibliography style are included without modifications.

```bash
python -B verify_aggregates.py
python -B quantiles.py
python -B figures.py
python -B paper_tables.py
bash paper/build.sh
```

## Authorized CPU replay

The original archive at bf62f933bcf9e6f537abca954e0e8ac33184a050 and local private records are required. The study depends on the archived protocol, pure trainer scoring code, selection rules, screen index and local offline tokenizers. The historical filtered data, fitted adapters and raw outputs are not in the sanitized archive. Protect the private directory. Do not rerun the GPU flow, any sealing command or the prospective decision scripts. Existing read-only data products are compared by content. Run the following from the AndroidControl checkout root with the recorded environments.

```bash
umask 077
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
W=experiments/data_engine/research_reassessment_2027/history_acl_v3
(cd "$W" && sha256sum --quiet -c confirmation_freeze.sha256 && sha256sum --quiet -c pilot_freeze.sha256)
python -Bu "$W/tests.py"
bash "$W/offline.sh" 3 rescore.py C A
python -Bu "$W/analysis3.py" archive
for p in E O G; do bash "$W/offline.sh" 3 score_generated.py "$p"; done
for p in P1 P2 M; do python -Bu "$W/inference.py" "$p"; done
python -Bu "$W/analysis3.py" all
python -Bu "$W/artifacts.py"
python -Bu "$W/technical.py"
python -Bu "$W/repeat_intervals.py"
python -Bu "$W/quantiles.py"
python -Bu "$W/verify_aggregates.py"
```

The original CPU setup used rebuild.py and inventory.py, then protocol3.py and offline.sh 3 prepare.py with P1 P2 E M O. The historical replay in rebuild.py redirects writes to this study. inventory.py checks the eligible GUIOdyssey annotation blob IDs and the prepared screen reference cache, verifies training image bytes and computes fresh RGB and 256-bit dHash values for the candidate screens. The source cohort and adapter audit is tied to the original inventory, not future jobs. See ACCESS.md. NumPy 2.3.5 was used for inference statistics, Pillow 12.0.0 for the inventory, Matplotlib 3.10.6 for figures. The model environment used Transformers 4.51.3, torch 2.6.0+cu124, tokenizers 0.21.4 and Pillow 11.2.1. No GPU is needed for analysis.

## Status and control

The owner ran as a single tmux session named ac-acl-v3-flow. A separate read-only per-UUID witness sampled roughly every second. The outer launcher was not used to spawn Codex. The existing six-hour monitor and registered holder service were preserved. The clock and command interface came from the attachment. From the repository root with W set as above, read status with `python -B "$W/private/control/launcher.py" status --repo "$PWD"`. During an active study only, request a drain with `python -B "$W/private/control/launcher.py" stop --repo "$PWD"`. This sets STOP_AFTER_PHASE. The driver finishes the running phase and checks restoration before stopping. DONE is terminal.

One log entry at the first startup poll predates creation of the witness file. The next three detached observations succeeded before any experiment. Controller health may be conservative during the transition between a ledger entry and the next independent sample. Rely on the full receipt and preflight sequence for each phase. Hardware registration, scheduler context, raw witness logs, raw token IDs and all participant-specific data are excluded from the sanitized package.
