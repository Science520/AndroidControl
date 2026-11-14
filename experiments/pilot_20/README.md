# AndroidControl relational-selection pilot experiments

This independent directory audits eligibility, prepares an approved-only dataset,
inventories local compute and pinned model files, and provides a standardized
zero-shot evaluator. It never writes to Label Studio or starts training.

Start with [REPORT.md](REPORT.md). The verified state on 2026-11-13 is:

- 20 source groups; four valid human draft-resolution submissions in Project 5.
- No full 20-task self_review project or approved real self_review group.
- Current source tasks 4, 6, 9, 13 differ from the frozen session. Old versions
  and native drafts remain preserved; this directory records those differences.
- Apple M4 / 16 GiB unified memory; no target weights or inference dependencies
  found in the scoped locations and active project environment.
- No real inference, training, or algorithm-effect estimate was performed.

## Reproduce the read-only audit and gated run

From `/Users/audrey/Desktop/AndroidControl`, with the existing Label Studio service
running on `127.0.0.1:8080`:

```sh
.venv/bin/python -B experiments/pilot_20/run.py run
```

Every invocation creates a new `runs/run-<UTC time>-<unique suffix>/`. It does not
overwrite previous runs. The first run supplies the requested root `REPORT.md`;
subsequent runs have their own complete `REPORT.md` and print that exact path.
`--offline-metadata` skips public Hugging Face metadata requests and records
unavailable metadata, without guessing sizes or hashes.

Each run preserves:

| Artifact | Meaning |
| --- | --- |
| `audit/live_projects.json` | Read-only native project/task/annotation/draft snapshot. Contains local annotation content; no service credentials. |
| `audit/status_by_group.csv` | Every pilot group, exact IDs, timestamps, content hashes, checks and exclusions. |
| `audit/draft_resolutions.json` | Submitted working versions and proof against frozen originals; never approval. |
| `audit/source_drift.json` | Exact changed source fields and preserved/current draft IDs. |
| `dataset/model_inputs.jsonl` | Only an external example ID and `{raw_screenshot, current_instruction}`. |
| `dataset/groups.evaluator_only.jsonl` | Approved groups, provenance, review status, four instructions, boxes and points. |
| `dataset/ground_truth.evaluator_only.jsonl` | Evaluator-only labels keyed by example ID. |
| `predictions.jsonl` | Standardized actions and raw responses from actually executed inference. Empty if blocked. |
| `metrics.json` | Group-aware metrics. N/A/null for unexecuted or failed model runs. |
| `per_group_results.csv`, `error_analysis.csv` | Actual per-group outcomes and provisional failure diagnostics; empty when not evaluated. |
| `model_comparison.md`, `model_inventory.json`, `hardware.json` | Model coverage, pinned weight metadata, memory estimates and actual environment. |
| `learning_feasibility.json` | Episode/duplicate-safe splits and matching diagnostics; no training launch. |
| `relational_features.jsonl`, `research_memo.md` | Exploratory features and the evidence/design limitations. |
| `reproducibility_config.yaml`, `code_snapshot/` | Exact command, code, environment, revisions, hashes, prompt and settings. |
| `source_preservation.json` | Unchanged original state/checkpoint/source-manifest/backup-manifest hashes. |
| `events.jsonl`, `run_status.json`, `failure.json` if failed | Blocked, failed and successful stages remain distinguishable. |
| `artifact_manifest.json` | SHA256 seal. Nested audit and dataset artifacts have separate seals. |

Verify a run without changing it:

```sh
.venv/bin/python -B experiments/pilot_20/run.py verify \
  experiments/pilot_20/runs/run-20261113T065456.047802Z-f6053a
```

The first execution's exact code is also preserved in
`code_snapshots/code-914ae65965bb5c2c/`, associated by its manifest with that run.
Later executions snapshot code inside their own run before doing any work.

## Eligibility and preservation

The newest canonical checkpoint is read and integrity-checked, never overwritten.
The existing approved collector is reused with its revision bookkeeping redirected
to the independent run directory. Only real pilot groups with valid human
`review_decision=approved`, `review_type=self_review`, exact source/review revision
bindings and passing content checks can enter the core dataset. Legacy synthetic
projects, rejected samples, draft resolutions and recommendations cannot grant
eligibility. Every excluded pilot group has an explicit reason record.

Native current data and frozen session data are both preserved in the experiment
audit. A mismatch does not authorize an automatic merge or source rebase. The
audit snapshot is not a substitute for an approved canonical checkpoint. If a
live review exists but has not been frozen, it cannot silently enter the fixed
evaluation set. Complete the human review and obtain a new canonical checkpoint
before rerunning the approved evaluation.

## Inference interface and adapters

`runtime.py` receives only the input manifest, image directory and model settings.
It does not receive evaluator labels or full annotation records. Its backend sees
only screenshot pixels and one instruction embedded in the fixed JSON-output
prompt. `protocol.py` handles scoring after inference. Do not pass evaluator files
to an inference server or prompt builder.

All four planned conditions use the same `json_unit` output contract:

```json
{"state":"click","x":0.25,"y":0.75}
```

```json
{"state":"abstain","reason":"not identifiable from the screenshot"}
```

The standardized output adds an `action` field and uses `null` coordinates for
invalid/abstaining actions. Bad JSON, duplicate keys, unknown fields, NaN,
non-numeric values, out-of-range coordinates, multiple actions and undeclared
coordinate formats are invalid. No clamping or unit guessing is performed.

An optional, separately declared `uitars_1000` parser accepts exactly
`click(start_box='(x,y)')` in a 0–1000 grid and divides by 1000. It is not enabled
in this run. It is a narrow format adapter, not a claim that the model has been
validated with it. The runner currently supplies the shared JSON prompt; a native
UI-TARS prompt profile would need explicit development validation and separate
configuration before using that parser. No fallback changes a model's task.

`configs/models.yaml` pins the four official repository commits. `local_path`
must point to a pre-existing snapshot whose safetensors hashes match the public
metadata. Local converted/quantized weights need their own declared model
condition and hashes. The loader uses `local_files_only=True` and
`trust_remote_code=False`; this tool has no weight-download command.

The optional Transformers adapter implements greedy decoding, one beam, a fixed
seed, strict deterministic algorithms and a native processor. Processor kwargs,
raw resolution, actual tensor shapes, prompt hashes and library versions are
recorded for any real inference. Unsupported kernels/backend initialization
remain failed runs; partial results are not primary model scores. The adapter is
**not live-validated** here because no approved dataset or local weights existed.

Use an isolated inference environment when setup becomes justified. Select and
pin compatible Torch/Transformers/Accelerate versions, verify device and model
loading on development inputs, and record that environment. Do not alter the
working Label Studio environment merely to run these experiments. No inference
libraries were installed by this task.

## Metrics, error analysis and uncertainty

All metrics use intended, half-open original-pixel target boxes:

1. Target Hit Rate: mean of the four instruction hit indicators.
2. Pair Joint Accuracy: one only if A1, A2, B1 and B2 all hit their intended box.
3. Intent Switch Accuracy: mean of joint correctness for (A1,B1) and (A2,B2).
4. Paraphrase Consistency: mean of correct-region pairs (A1,A2) and (B1,B2).
5. Invalid Action Rate: fraction invalid or abstaining. Abstention is additionally
   reported separately for evaluated groups.
6. The same outcomes are reported by contrast type and per group.

Metrics 2–4 are correlated summaries, not independent evidence. Wrong or invalid
actions are misses. Missing inference records indicate an incomplete run and
cannot be relabeled as model abstention. Group-level rows feed an episode-cluster
bootstrap by default; group-cluster bootstrap is configurable. Fewer than two
clusters produces no interval, and pilot intervals do not establish significance.

Wrong-region contrast categories, same cross-intent locations, paraphrase
membership changes and near-box misses are diagnostics. A coordinate alone
cannot prove which outside UI control was identified or separate language error
from localization error. Near misses are explicitly provisional/manual-review
candidates. No semantic explanations are invented from a point.

## Learning and relational analysis limits

Experiment 2 is blocked until real Experiment 1 succeeds. The learning module
does not train. It implements connected episode/duplicate-image splits and
candidate samplers for random individuals, balanced intents, paraphrase pairs
and complete relational quartets, with seeds 13, 37, 71. It reports sample counts
and per-image exposure and refuses to imply token matching without actual
tokenization. Exact per-image exposure plus unique quartet selection can make
the comparison arms identical; no silent relaxation is applied.

Relational features preserve same-state/target relations, lexical overlap and,
when real predictions exist, prediction distance and joint correctness. Lexical
Jaccard is not semantic embedding similarity. Unavailable embeddings, losses and
causal training benefits remain null. Read the research memo before interpreting
pairwise diagnostics as data-selection evidence.

## Verification

Synthetic fixtures test metrics against hand-calculated outcomes, strict output
parsing, cluster uncertainty, no-label input boundaries, screenshot checksums,
episode/duplicate splits, exposure confounds, zero-data inference guards,
append-only artifacts and submitted-versus-approved eligibility. They are not
model predictions or pilot training results.

```sh
.venv/bin/python -B -m pytest -q tests experiments/pilot_20/tests \
  -o cache_dir=experiments/pilot_20/.pytest_cache
```
