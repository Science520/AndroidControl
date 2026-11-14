# AndroidControl pilot experiments — verified status and feasibility

Report date: 2026-11-13 (Asia/Shanghai). Snapshot time: 2026-11-13T06:54:59.600103+00:00.
This is a pilot protocol and feasibility record, not evidence for a new selection algorithm.

## 1. Verified dataset and human review

Inspected all local Label Studio projects and native submissions through read-only
API calls. Original pilot: Project 1,
20 groups. Valid draft-resolution submissions:
**4/4**, in Project 5, tasks 34–37,
annotation IDs [23, 24, 25, 26]. They validate against the
preserved frozen originals; they do not contain self_review approval.

Full 20-task self_review project exists: **False**;
completed: **False**.
Approved self-reviewed primary dataset: **0 groups,
0 instructions**. Excluded: **20 groups**.
Current source statuses: `{"draft": 2, "rejected": 1, "submitted": 17}`.
Human review decisions: `{"awaiting_review": 20}`.
The existing source rejection is retained; it is not an agent-issued review rejection.
Legacy synthetic projects [3, 2] are excluded.

Latest canonical checkpoint: `/Users/audrey/Desktop/AndroidControl/checkpoints/checkpoint-20261112T075904.481086Z-137291`
(ID `ebd298c382f1e2e722dde77348e6a23d5b1b7fe9599d1a7b164605a055414066`). Newest checkpoint containing the four resolutions:
**none found**. The newest canonical
checkpoint predates the November 13 human resolution submissions. A sealed,
independent experiment audit now preserves the current submissions and old
drafts; it is not an approval checkpoint and does not rebase their source links.

Source tasks with drift relative to the frozen session: **[4, 6, 9, 13]**.
Current Project 1 no longer matches the frozen versions, and native drafts 25/44
are absent there; the originals and those drafts remain in preserved snapshots.
The current Project 1 state was not changed by this experiment. Resolving these
differences requires explicit source-version reconciliation before the original
advance workflow can safely reuse its links.

Exact task/annotation IDs, timestamps, hashes, checks and every exclusion reason:
[status_by_group.csv](runs/run-20261113T065456.047802Z-f6053a/audit/status_by_group.csv),
[draft resolutions](runs/run-20261113T065456.047802Z-f6053a/audit/draft_resolutions.json),
[source differences](runs/run-20261113T065456.047802Z-f6053a/audit/source_drift.json),
[exclusions](runs/run-20261113T065456.047802Z-f6053a/audit/exclusions.jsonl).

## 2. Hardware and model inventory

Apple M4; 16 GiB unified memory;
97.9 GiB free disk at inventory time.
Apple unified memory is shared with the OS and applications. This machine has no
separate NVIDIA VRAM pool. No target weights were found in the scoped standard
caches or configured local model directories. Torch/Transformers/MLX were not
installed in the active experiment environment at inspection time.

| Model | Raw weight files (GB) | Estimated FP16 runtime (GiB) | Local run |
| --- | ---: | --- | --- |
| [Qwen/Qwen2.5-VL-3B-Instruct](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct) | 7.51 | 9.99–13.99 (estimate) | blocked_no_approved_data |
| [Qwen/Qwen2.5-VL-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct) | 16.58 | 18.45–22.45 (estimate) | blocked_no_approved_data |
| [ByteDance-Seed/UI-TARS-1.5-7B](https://huggingface.co/ByteDance-Seed/UI-TARS-1.5-7B) | 33.17 | 18.45–22.45 (estimate) | blocked_no_approved_data |
| [HuggingFaceTB/SmolVLM2-2.2B-Instruct](https://huggingface.co/HuggingFaceTB/SmolVLM2-2.2B-Instruct) | 8.99 | 7.18–11.18 (estimate) | blocked_no_approved_data |

Sizes and SHA256 values come from pinned official Hugging Face repository
metadata, not weight downloads. Runtime ranges are **unmeasured planning estimates**:
FP16 parameter bytes plus 3–7 GiB overhead, with a separate 4 GiB OS reserve.
Raw UI-TARS and SmolVLM2 files are F32, so download size differs from hypothetical
FP16 runtime storage. The unquantized 7B candidates exceed this machine's
practical memory budget. Qwen 3B and SmolVLM2 remain candidates requiring real
backend and peak-memory checks, not verified working local models. Quantization
would be a separate, explicitly hashed condition.

[Full inventory](runs/run-20261113T065456.047802Z-f6053a/model_inventory.json) and
[environment](runs/run-20261113T065456.047802Z-f6053a/hardware.json) preserve revisions, weight hashes, package
versions, preprocessing and scope. No weights or inference packages were downloaded.

## 3. Multi-model zero-shot evaluation

**No real model evaluation was executed.** There are no model-generated predictions or numerical performance results.
Current run statuses are listed in the comparison file; each blocked or failed
model retains its specific gate reasons.
`null` / N/A means not evaluated, not zero accuracy or zero invalid actions.
No substitute results are invented. UI-TARS shares Qwen architecture; SmolVLM2
supplies a separate family.

[Model comparison](runs/run-20261113T065456.047802Z-f6053a/model_comparison.md),
[predictions.jsonl](runs/run-20261113T065456.047802Z-f6053a/predictions.jsonl),
[metrics.json](runs/run-20261113T065456.047802Z-f6053a/metrics.json),
[reproducibility configuration](runs/run-20261113T065456.047802Z-f6053a/reproducibility_config.yaml).

The inference interface accepts only the original screenshot and one instruction.
Model inputs are physically separate from evaluator-only ground truth. A shared
prompt requests a normalized [0,1] click JSON or explicit abstention. No goal,
source action, tree, target label, box, coordinates, sibling instruction or
explanation enters the prompt. Native processors may resize the original image;
actual input tensor shapes are logged for any future executed inference. Output
units are never guessed and coordinates are never clamped.

## 4. Group-level results and metric definitions

| Source task | Group | Source status | Resolution annotation | Self-review | Eligible |
| ---: | --- | --- | ---: | --- | --- |
| 1 | ac-b31b499067956f95033326cb | submitted | — | awaiting_review | False |
| 2 | ac-82aa9120fbbb521ef1efb884 | rejected | — | awaiting_review | False |
| 3 | ac-ec00064962457b59fa4f8c1d | submitted | — | awaiting_review | False |
| 4 | ac-7f4ab17f8de19be2afbb7ced | draft | 23 | awaiting_review | False |
| 5 | ac-61d0585c61f114c25c6adced | submitted | 24 | awaiting_review | False |
| 6 | ac-5f7557052ab5e72106c154a3 | submitted | — | awaiting_review | False |
| 7 | ac-66e0ca6ccebaa5031408e9f8 | submitted | — | awaiting_review | False |
| 8 | ac-8654b9f9a8c2aef1f954274a | submitted | — | awaiting_review | False |
| 9 | ac-98c93bfba46bb71feaa72b70 | draft | 25 | awaiting_review | False |
| 10 | ac-8023f9672d560057fca23bf1 | submitted | — | awaiting_review | False |
| 11 | ac-6bbc4492888852cbc9fb5456 | submitted | — | awaiting_review | False |
| 12 | ac-7e0614812885d56abb6b12b2 | submitted | — | awaiting_review | False |
| 13 | ac-7a52f012f26d0c8c07476d39 | submitted | 26 | awaiting_review | False |
| 14 | ac-fbfe8b77cf58aca2b3ae3d3e | submitted | — | awaiting_review | False |
| 15 | ac-474d11677d1c6cabc81c9529 | submitted | — | awaiting_review | False |
| 16 | ac-d848a4b9bc2f9efffc3c9b66 | submitted | — | awaiting_review | False |
| 17 | ac-66e08c12be5ed0fbfa0401d5 | submitted | — | awaiting_review | False |
| 18 | ac-af925da7dc2c07f709330b44 | submitted | — | awaiting_review | False |
| 19 | ac-097cdd6de4908af7b9af78f7 | submitted | — | awaiting_review | False |
| 20 | ac-41ec59a036a5b0ca7eaab514 | submitted | — | awaiting_review | False |

These rows show eligibility, not model performance. Model performance appears
only for completed eligible runs in [per-group results](runs/run-20261113T065456.047802Z-f6053a/per_group_results.csv).

Target Hit Rate averages four intended-box hit indicators. Pair Joint Accuracy
requires all four hits. Intent Switch Accuracy averages the two joint transitions
(A1,B1) and (A2,B2). Paraphrase Consistency averages correct-region pair indicators
for (A1,A2) and (B1,B2). These related metrics are not independent evidence.
Invalid Action Rate includes invalid outputs and explicit abstentions; abstentions
are also reported separately. Half-open original-pixel box boundaries are used.
Missing inference records are run failures, not counted as model abstentions.

Uncertainty uses seeded episode-cluster bootstrap (2,000 resamples); group-cluster
bootstrap is configurable. Four variants are never independent bootstrap units.
Fewer than two clusters yields no interval. A tiny pilot interval would not justify
a significance claim; unexecuted models have no interval.

## 5. Error analysis

[error_analysis.csv](runs/run-20261113T065456.047802Z-f6053a/error_analysis.csv) contains diagnostics only for
complete inference runs; empty output without a completed run is not zero errors.
Implemented diagnostics flag wrong A/B regions,
outside-both predictions, same cross-intent coordinates, paraphrase membership
instability, invalid actions and near-box misses. Categories cover object,
attribute, function, spatial, instruction-insensitivity, paraphrase and invalid
failures. A single predicted coordinate cannot identify the model's internal
target choice, distinguish all outside controls, or establish a language versus
localization cause. Near misses remain candidates for manual review, not proof
that the correct object was recognized.

## 6. Learning feasibility

Status: **blocked_experiment_1_not_successful**. Training executed: **False**.
The sequential gate requires a successful Experiment 1 before training; this
pipeline prepares feasibility checks and never launches training automatically.
[Learning plan](runs/run-20261113T065456.047802Z-f6053a/learning_feasibility.json).
Current splits: seed 13: 0 train / 0 validation / 0 test groups; seed 37: 0 train / 0 validation / 0 test groups; seed 71: 0 train / 0 validation / 0 test groups.
No held-out examples are invented. Split code keeps episode and exact-image
duplicate components together. Proposed seeds are 13, 37 and 71. Model weights,
nonpadding tokens, screenshot exposure, optimization steps and configuration must
all match before a comparison runs. The quartet/unique-sample exposure constraint
can collapse all four sampling arms; this is reported rather than relaxed silently.

## 7. Small-pilot limitations

Twenty candidate groups are not twenty approved groups. Self-review alone does
not establish inter-annotator agreement; screenshot-local counterfactual targets
are not executed-action success evidence. Source-version drift and missing human
approvals precede any model limitation. A 20-group pilot would still support only
pipeline feasibility, with few independent episodes and app/contrast strata. No
final generalization or statistical significance is claimed.

## 8. Relational utility hypothesis

The present evidence **fails to test the training/data-efficiency hypothesis**.
Zero-shot diagnostics alone would not establish a selection benefit.
[Research memo](runs/run-20261113T065456.047802Z-f6053a/research_memo.md) and
[exploratory feature schema/output](runs/run-20261113T065456.047802Z-f6053a/relational_features.jsonl) distinguish
individual quality, lexical proxies, missing semantic embeddings and unknown
causal pair-preservation benefit. No per-sample loss was measured.

## 9. Recommended next experiments

1. Reconcile the recorded Project 1 changes against frozen originals and submitted
   working copies without overwriting history or treating resolution as approval.
2. Complete all 20 human self_review decisions and freeze them in a new canonical
   checkpoint. Exclude every rejected, unresolved or structurally invalid group.
3. Use an isolated inference environment and a hash-pinned local 3B model, or
   explicitly selected compute with adequate memory. Validate the coordinate
   adapter on development examples, then freeze prompts before evaluation.
4. Run the same approved dataset across at least three feasible model conditions,
   including a separate architecture family. Inspect per-group failures before
   considering training. Do not select prompts or hyperparameters on final test.

## 10. Larger-scale training and selection design

Propose a stratified 200–400-group feasibility expansion across independent
episodes and apps, subject to annotation cost and a prospective precision/power
calculation from real pilot variability. Preserve duplicate/episode components,
separate training/validation/sealed-test partitions, and pre-register training
budgets and selection units. Compare individual-quality, diversity, intent,
paraphrase and relational baselines with three seeds and identical initialization.
Log actual tokens and image exposure, abort unmatched comparisons, and report
episode-bootstrap uncertainty on held-out differences. More than four variants
per screen or a distinct paired-presentation experiment may be needed to identify
relational effects under exact exposure controls. This is a proposed design;
annotation protocols and source labels were not changed.

## Reproduction and preservation

The exact command, input hashes, code tree hashes, pinned model revisions, package
versions, seeds, preprocessing, prompt and decoding settings are in
[reproducibility_config.yaml](runs/run-20261113T065456.047802Z-f6053a/reproducibility_config.yaml).
[Run events](runs/run-20261113T065456.047802Z-f6053a/events.jsonl) and [model statuses](runs/run-20261113T065456.047802Z-f6053a/run_status.json)
record blocked/failed/successful states separately. Outputs are append-only in
this independent run directory and sealed by SHA256 manifests. There were no
Label Studio writes, original annotation overwrites, draft deletions, Android
actions, transactions, model downloads, training runs or test-label training uses.
