# Validation receipt — 2026-11-13

No real model predictions or training results are represented by the synthetic
test fixtures.

The following command completed with **40 passed** (one pre-existing pytz
deprecation warning):

```sh
.venv/bin/python -B -m pytest -q tests experiments/pilot_20/tests \
  -o cache_dir=experiments/pilot_20/.pytest_cache
```

The finalized read-only execution is
[`runs/run-20261113T070217.701659Z-64f9d6/`](runs/run-20261113T070217.701659Z-64f9d6/).
Its [complete report](runs/run-20261113T070217.701659Z-64f9d6/REPORT.md),
[source-preservation evidence](runs/run-20261113T070217.701659Z-64f9d6/source_preservation.json),
and [SHA256 artifact manifest](runs/run-20261113T070217.701659Z-64f9d6/artifact_manifest.json)
are preserved independently of the first execution. The requested root
[REPORT.md](REPORT.md) remains the first read-only audit report; its factual
eligibility and hardware findings agree with the final execution.

Verification confirmed:

- All **65** manifest-listed files in the final run are intact, including nested
  audit/dataset manifests and the executed source snapshot.
- All **89** protected original state, checkpoint, source-manifest and backup-
  manifest files have unchanged hashes.
- The first execution remains intact (38 files under its legacy manifest, plus
  recursively verified audit/dataset manifests and its separately archived code).
- All local links in both reports and the experiment README resolve.
- All 20 pilot exclusions have explicit reasons.
- All four draft-resolution submissions validate against their frozen originals.
- No real approved self_review group exists in the inspected canonical data.
- All four model conditions have `model_loaded=false`; `predictions.jsonl` is
  empty and their metric values are null rather than fabricated zeros.
- Learning is blocked because Experiment 1 has not succeeded. No weights or
  inference libraries were downloaded, and no Label Studio mutation was made.

The final artifact ID is:
`7a877578a36b7a63dd35ac80596b073551e60fd555a37ff5a54636652947ac6a`.

Recheck the final run with:

```sh
.venv/bin/python -B experiments/pilot_20/run.py verify \
  experiments/pilot_20/runs/run-20261113T070217.701659Z-64f9d6
```

Live VLM loading, coordinate generation, peak memory and fine-tuning are **not
validated** by these tests. They require approved data, locally available weights
and a compatible inference environment. Passing evaluator tests is not evidence
for the relational-selection hypothesis.
