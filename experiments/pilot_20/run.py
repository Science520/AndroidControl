#!/usr/bin/env python3
"""Reproducible, read-only pilot experiments; see README.md for commands."""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import shlex
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import yaml

from androidcontrol_annotation.io import Config

from common import dump, jsonl, load_jsonl, new_run, object_hash, seal, sha256, table, utcnow, verify_seal
from dataset import audit_and_prepare
from inventory import inventory
from learning import learning_plan
from protocol import METRICS, evaluate, parse_response, relational_features
from runtime import PROMPT, infer

ROOT = Path(__file__).resolve().parent


def log(out, stage, status, **details):
    with (out / "events.jsonl").open("a") as f:
        f.write(json.dumps({"time": utcnow(), "stage": stage, "status": status, **details}, ensure_ascii=False) + "\n")


def text_file(path, text):
    with Path(path).open("x") as f:
        f.write(text)


def empty_metrics(reason):
    return {"status": "not_evaluated", "reason": reason, "groups": 0, "instructions": 0,
            "aggregate": {k: None for k in METRICS}, "per_contrast_type": {}, "uncertainty": {"ci95": None, "reason": "No completed eligible inference run"}}


def write_results(out, groups, predictions, statuses, model_config):
    by_model = defaultdict(list)
    for p in predictions:
        by_model[p["model_id"]].append(p)
    per_group, errors, result = [], [], {}
    bc = model_config["bootstrap"]
    for model_id, status in statuses.items():
        if status["status"] == "succeeded":
            metrics, rows, failures = evaluate(groups, by_model[model_id], bc["unit"], bc["seed"], bc["replicates"])
            per_group += [{"model_id": model_id, **row} for row in rows]
            errors += [{"model_id": model_id, **row} for row in failures]
        else:
            metrics = empty_metrics(status["status"])
        result[model_id] = metrics
    jsonl(out / "predictions.jsonl", predictions)
    dump(out / "metrics.json", {"approved_groups": len(groups), "models": result,
                               "metric_policy": "Invalid and abstaining outputs count as misses; unexecuted/failed runs have null metrics, not zero accuracy."})
    table(out / "per_group_results.csv", per_group, ["model_id", "group_id", "episode_id", *METRICS])
    table(out / "error_analysis.csv", errors, ["model_id", "group_id", "variant_id", "category", "causal_attribution", "manual_review_required"])
    lines = ["# Model comparison", "", "Only complete runs on the same approved self_review set are comparable. N/A means not evaluated.", "",
             "| Model | Status | Groups | Hit rate | All-four joint | Intent switch | Paraphrase consistency | Invalid rate |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for mid, m in result.items():
        values = ["N/A" if m["aggregate"][k] is None else f"{m['aggregate'][k]:.4f}" for k in METRICS]
        lines.append(f"| {mid} | {statuses[mid]['status']} | {m['groups']} | " + " | ".join(values) + " |")
    lines += ["", "UI-TARS is Qwen-based and is not an independent VLM family. SmolVLM2 is the planned independent architecture family.",
              "All models receive the same normalized-click JSON prompt. Native processor resolution differs and must be reported; no inference adapter has been live-validated on this machine yet.",
              "No absent model is replaced by synthetic predictions. No raw model outputs were generated when eligibility or local-weight gates blocked a run.", ""]
    text_file(out / "model_comparison.md", "\n".join(lines))
    return result


def research_memo(groups, summary, statuses):
    completed = sum(s["status"] == "succeeded" for s in statuses.values())
    return f'''# Exploratory relational utility memo

## What the current evidence tests

There are {len(groups)} approved self-reviewed groups and {completed} completed model
runs. The current artifacts **fail to test** whether relational preservation
improves data efficiency. Draft reconciliation is not approval. No observed
pair-preservation benefit, model loss, embedding diversity or semantic
similarity is claimed. Empty feature/results files mean unavailable evidence.

## Candidate relationship features

Same image and different annotated targets define a controlled contrast;
within-intent paraphrase pairs test invariance. Cross-intent model prediction
distance and intended-region membership can expose instruction insensitivity.
These are useful diagnostic candidates, not empirically validated selection
features. A lexical Jaccard baseline is implemented and explicitly distinguished
from semantic embedding similarity. Optional embeddings, teacher-forced losses
and training-induced gains need pinned encoders/backends and approved data.

Individual quality should be measured separately through verified provenance,
annotation clarity and training-pool-only model loss or grounding success.
Compare those scores against intent coverage, a frozen embedding-diversity
baseline, and selected relational units at the same measured budgets. Correlation
with joint accuracy alone does not establish complementary causal information;
joint correctness also depends on marginal sample difficulty. Fit a marginal-only
baseline before testing whether relation features explain residual held-out gain.

## A matching constraint exposed by the pilot design

Define pair-preserving here as retaining the complete A1/A2/B1/B2 quartet.
With unique examples, quartet selection exposes each selected screenshot four
times. Exact per-screenshot exposure matching then forces every comparison
strategy to include all four examples for those screenshots: the arms collapse
to the same selected dataset. Padding to equal sequence length also does not
equalize nonpadding training-token budgets. The current code reports unmatched
sampling proposals and never treats them as controlled learning results.

This is an analytic design limitation, not a measured negative result. Possible
future designs include a larger candidate set with more than four variants per
screen, or a separately pre-registered exposure-with-replacement experiment
that reports repeated examples and changes the estimand explicitly. Another
option is to keep the exact example multiset fixed and vary paired presentation
or a relational objective, which tests training organization rather than data
selection. None of these changes is applied to the annotation protocol here.

## Missing evidence and next annotations

First complete and freeze human self_review, reconcile the recorded source-version
drift, and validate at least one real inference adapter. Then compare at least
three feasible models, including a genuinely separate family; use episode-cluster
uncertainty and per-group failure inspection. Do not tune prompts on the eventual
test set or call this pilot an independent test benchmark.

For a larger feasibility phase, propose 200–400 approved groups from independent
episodes, with planned coverage of object, attribute, function, spatial and scope
contrasts, app diversity, small controls, hard distractors and both visibly clear
and deliberately rejected cases. Set the final size using pilot effect variability
and annotation cost rather than asserting this count has statistical power.
Maintain episode/duplicate-image components, a validation split and a sealed
test split. If studying richer relational units, obtain explicit human agreement
on additional paraphrases and record actual human/AI authorship; do not relabel
existing source text automatically. Independent second review of a stratified
subset is needed to estimate annotation disagreement beyond self-review.

## Proposed larger-scale comparison

Use a fixed base initialization and tokenizer per seed, at least three seeds,
pre-registered budgets, and one selected training pool per strategy. Log unique
examples, repetitions, actual nonpadding tokens, visual tokens, screenshot
exposure and optimization steps. Abort a comparison if matching fails. Train only
on the training partition; use validation for any tuning and inspect the sealed
test once. Compare random individual sampling, intent coverage, paraphrase units,
relational units, individual-quality ranking and embedding diversity. Report
learning curves and paired episode-level bootstrap intervals of held-out model
differences. Freeze the sampling algorithm before the larger test; this pilot
does not establish a new algorithm or statistical significance.
'''


def report(out, summary, machine, models, statuses, learning, prefix=""):
    link = lambda p: prefix+p
    ram = machine.get("hw.memsize")
    ram_label = f"{int(ram)/(1024**3):.0f} GiB unified memory" if str(ram).isdigit() else "RAM unreadable in this environment"
    cp = summary["latest_canonical_checkpoint"]
    completed = [m for m, s in statuses.items() if s["status"] == "succeeded"]
    evaluation_text = ("**No real model evaluation was executed.** There are no model-generated predictions or numerical performance results."
                       if not completed else f"Completed real inference for {len(completed)} model conditions: {', '.join(completed)}. See the comparison and per-group files for measured results.")
    split_text = "; ".join(f"seed {s['seed']}: {s['counts']['train']} train / {s['counts']['validation']} validation / {s['counts']['test']} test groups" for s in learning["splits"])
    rows = list(csv.DictReader((out / "audit/status_by_group.csv").open()))
    model_table = ["| Model | Raw weight files (GB) | Estimated FP16 runtime (GiB) | Local run |", "| --- | ---: | --- | --- |"]
    for m in models:
        size = f"{m['weight_file_bytes']/1e9:.2f}" if m.get("weight_file_bytes") else "unknown"
        est = "–".join(str(x) for x in m.get("estimated_fp16_inference_memory_gib", [])) or "unknown"
        model_table.append(f"| [{m['repo_id']}]({m['source']}) | {size} | {est} (estimate) | {statuses[m['model_id']]['status']} |")
    group_table = ["| Source task | Group | Source status | Resolution annotation | Self-review | Eligible |", "| ---: | --- | --- | ---: | --- | --- |"]
    group_table += [f"| {r['source_task_id']} | {r['group_id']} | {r['source_status']} | {r['resolution_annotation_id'] or '—'} | {r['review_decision']} | {r['primary_eligible']} |" for r in rows]
    return f'''# AndroidControl pilot experiments — verified status and feasibility

Report date: 2026-11-13 (Asia/Shanghai). Snapshot time: {summary['audited_at']}.
This is a pilot protocol and feasibility record, not evidence for a new selection algorithm.

## 1. Verified dataset and human review

Inspected all local Label Studio projects and native submissions through read-only
API calls. Original pilot: Project {summary['source_project_id']},
{summary['pilot_groups']} groups. Valid draft-resolution submissions:
**{summary['valid_draft_resolutions']}/4**, in Project 5, tasks 34–37,
annotation IDs {summary['resolution_annotation_ids']}. They validate against the
preserved frozen originals; they do not contain self_review approval.

Full 20-task self_review project exists: **{summary['full_self_review_project_exists']}**;
completed: **{summary['full_self_review_complete']}**.
Approved self-reviewed primary dataset: **{summary['approved_self_review_groups']} groups,
{summary['core_instructions']} instructions**. Excluded: **{summary['excluded_groups']} groups**.
Current source statuses: `{json.dumps(summary['source_status_counts'], sort_keys=True)}`.
Human review decisions: `{json.dumps(summary['human_review_decision_counts'], sort_keys=True)}`.
The existing source rejection is retained; it is not an agent-issued review rejection.
Legacy synthetic projects {summary['synthetic_projects_excluded']} are excluded.

Latest canonical checkpoint: `{cp['path']}`
(ID `{cp['checkpoint_id']}`). Newest checkpoint containing the four resolutions:
**{summary['latest_checkpoint_with_resolutions'] or 'none found'}**. The newest canonical
checkpoint predates the November 13 human resolution submissions. A sealed,
independent experiment audit now preserves the current submissions and old
drafts; it is not an approval checkpoint and does not rebase their source links.

Source tasks with drift relative to the frozen session: **{summary['source_drift_task_ids']}**.
Current Project 1 no longer matches the frozen versions, and native drafts 25/44
are absent there; the originals and those drafts remain in preserved snapshots.
The current Project 1 state was not changed by this experiment. Resolving these
differences requires explicit source-version reconciliation before the original
advance workflow can safely reuse its links.

Exact task/annotation IDs, timestamps, hashes, checks and every exclusion reason:
[status_by_group.csv]({link('audit/status_by_group.csv')}),
[draft resolutions]({link('audit/draft_resolutions.json')}),
[source differences]({link('audit/source_drift.json')}),
[exclusions]({link('audit/exclusions.jsonl')}).

## 2. Hardware and model inventory

{machine.get('machdep.cpu.brand_string')}; {ram_label};
{int(machine['storage_bytes']['free'])/(1024**3):.1f} GiB free disk at inventory time.
Apple unified memory is shared with the OS and applications. This machine has no
separate NVIDIA VRAM pool. No target weights were found in the scoped standard
caches or configured local model directories. Torch/Transformers/MLX were not
installed in the active experiment environment at inspection time.

{chr(10).join(model_table)}

Sizes and SHA256 values come from pinned official Hugging Face repository
metadata, not weight downloads. Runtime ranges are **unmeasured planning estimates**:
FP16 parameter bytes plus 3–7 GiB overhead, with a separate 4 GiB OS reserve.
Raw UI-TARS and SmolVLM2 files are F32, so download size differs from hypothetical
FP16 runtime storage. The unquantized 7B candidates exceed this machine's
practical memory budget. Qwen 3B and SmolVLM2 remain candidates requiring real
backend and peak-memory checks, not verified working local models. Quantization
would be a separate, explicitly hashed condition.

[Full inventory]({link('model_inventory.json')}) and
[environment]({link('hardware.json')}) preserve revisions, weight hashes, package
versions, preprocessing and scope. No weights or inference packages were downloaded.

## 3. Multi-model zero-shot evaluation

{evaluation_text}
Current run statuses are listed in the comparison file; each blocked or failed
model retains its specific gate reasons.
`null` / N/A means not evaluated, not zero accuracy or zero invalid actions.
No substitute results are invented. UI-TARS shares Qwen architecture; SmolVLM2
supplies a separate family.

[Model comparison]({link('model_comparison.md')}),
[predictions.jsonl]({link('predictions.jsonl')}),
[metrics.json]({link('metrics.json')}),
[reproducibility configuration]({link('reproducibility_config.yaml')}).

The inference interface accepts only the original screenshot and one instruction.
Model inputs are physically separate from evaluator-only ground truth. A shared
prompt requests a normalized [0,1] click JSON or explicit abstention. No goal,
source action, tree, target label, box, coordinates, sibling instruction or
explanation enters the prompt. Native processors may resize the original image;
actual input tensor shapes are logged for any future executed inference. Output
units are never guessed and coordinates are never clamped.

## 4. Group-level results and metric definitions

{chr(10).join(group_table)}

These rows show eligibility, not model performance. Model performance appears
only for completed eligible runs in [per-group results]({link('per_group_results.csv')}).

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

[error_analysis.csv]({link('error_analysis.csv')}) contains diagnostics only for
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

Status: **{learning['status']}**. Training executed: **False**.
The sequential gate requires a successful Experiment 1 before training; this
pipeline prepares feasibility checks and never launches training automatically.
[Learning plan]({link('learning_feasibility.json')}).
Current splits: {split_text}.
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
[Research memo]({link('research_memo.md')}) and
[exploratory feature schema/output]({link('relational_features.jsonl')}) distinguish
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
[reproducibility_config.yaml]({link('reproducibility_config.yaml')}).
[Run events]({link('events.jsonl')}) and [model statuses]({link('run_status.json')})
record blocked/failed/successful states separately. Outputs are append-only in
this independent run directory and sealed by SHA256 manifests. There were no
Label Studio writes, original annotation overwrites, draft deletions, Android
actions, transactions, model downloads, training runs or test-label training uses.
'''


def run(args):
    out = new_run(ROOT / "runs")
    command = shlex.join([sys.executable, *sys.argv])
    dump(out / "invocation.json", {"command": command, "cwd": str(Path.cwd()), "started_at": utcnow()})
    log(out, "pipeline", "started", command=command)
    try:
        cfg = Config(args.config)
        code_files = [*ROOT.glob("*.py"), *ROOT.glob("tests/*.py"), *ROOT.glob("configs/*"), *ROOT.parents[1].joinpath("src/androidcontrol_annotation").glob("*.py")]
        code_hashes = {str(p.relative_to(cfg.root)): sha256(p) for p in sorted(code_files)}
        for relative in code_hashes:
            dest = out / "code_snapshot" / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(cfg.root / relative, dest)
        protected = [cfg.state_root/"projects.json", cfg.state_root/"revisions.json", cfg.canonical/"source_manifest.json"]
        protected += [p for p in cfg.checkpoints_root.rglob("*") if p.is_file()]
        protected += list(cfg.backups_root.glob("*/backup_manifest.json"))
        protected_hashes = {str(p): sha256(p) for p in protected if p.is_file()}
        config = yaml.safe_load(Path(args.models).read_text())
        ids = [m["id"] for m in config["models"]]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate model IDs")
        log(out, "audit", "started")
        groups, summary = audit_and_prepare(cfg, out)
        log(out, "audit", "completed", approved_groups=len(groups), source_drift_tasks=summary["source_drift_task_ids"])
        machine, inventory_records = inventory(config["models"], out, args.offline_metadata)
        log(out, "inventory", "completed", weights_downloaded=False)
        by_id = {m["model_id"]: m for m in inventory_records}
        statuses, predictions = {}, []
        for model in config["models"]:
            record = by_id[model["id"]]
            memory_blocked = record.get("local_memory_assessment") == "not_feasible_unquantized_with_4GiB_OS_reserve"
            if groups and memory_blocked:
                rows, status = [], {"status": "blocked_insufficient_estimated_memory", "model_loaded": False,
                                    "estimated_fp16_inference_memory_gib": record["estimated_fp16_inference_memory_gib"]}
            else:
                rows, status = infer(model, record["local_weights"], out/"dataset/model_inputs.jsonl", out/"dataset", parse_response)
            status["model_revision"] = model["revision"]
            status["weight_checkpoint_hash"] = record["local_weights"].get("checkpoint_hash")
            status["gates"] = (["no_approved_self_review_data"] if not groups else []) + ([] if record["local_weights"]["available"] else ["no_pinned_local_weights"]) + ([] if machine["packages"].get("torch") and machine["packages"].get("transformers") else ["inference_dependencies_absent"]) + (["insufficient_estimated_memory"] if memory_blocked else [])
            statuses[model["id"]] = status
            predictions += rows
            log(out, model["id"], status["status"], gates=status["gates"], prediction_records=len(rows))
        metrics = write_results(out, groups, predictions, statuses, config)
        eligible_predictions = [p for p in predictions if statuses[p["model_id"]]["status"] == "succeeded"]
        jsonl(out / "relational_features.jsonl", relational_features(groups, eligible_predictions))
        learn = learning_plan(groups, any(s["status"] == "succeeded" for s in statuses.values()))
        dump(out / "learning_feasibility.json", learn)
        text_file(out / "research_memo.md", research_memo(groups, summary, statuses))
        dump(out / "run_status.json", {"status": "blocked_no_approved_data" if not groups else "complete" if all(s["status"] == "succeeded" for s in statuses.values()) else "incomplete_model_coverage",
                                      "models": statuses, "learning": learn["status"], "real_training_runs": 0})
        if any(sha256(cfg.root / p) != h for p, h in code_hashes.items()):
            raise RuntimeError("Experiment code changed during the run; preserve this failed run and rerun")
        if any(sha256(p) != h for p, h in protected_hashes.items()):
            raise RuntimeError("Protected source/checkpoint/state files changed during this read-only run")
        dump(out / "source_preservation.json", {"verified_at": utcnow(), "unchanged_file_hashes": protected_hashes,
                                               "label_studio_mutation_calls": 0, "note": "No credentials or live database files were read into this hash list."})
        git = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
        reproduction = {"command": command, "cwd": str(Path.cwd()), "code_git_head": git.stdout.strip(),
                        "code_files_sha256": code_hashes, "code_snapshot": "code_snapshot/",
                        "dataset": json.loads((out/"dataset/dataset_manifest.json").read_text()), "models": config,
                        "hardware": machine, "model_inventory": inventory_records, "prompt_template": PROMPT,
                        "generation": {"do_sample": False, "num_beams": 1, "max_new_tokens": 128},
                        "model_input_policy": "raw screenshot + one current instruction only", "coordinate_units": "[0,1] from top-left",
                        "training": {"executed": False, "test_labels_used": False}, "backend_live_validated": any(s["status"] == "succeeded" for s in statuses.values())}
        text_file(out / "reproducibility_config.yaml", yaml.safe_dump(reproduction, allow_unicode=True, sort_keys=False))
        text_file(out / "REPORT.md", report(out, summary, machine, inventory_records, statuses, learn))
        log(out, "pipeline", "completed_with_blockers" if any(s["status"] != "succeeded" for s in statuses.values()) else "completed")
        seal(out)
        # First report is the requested landing artifact. Future runs keep their
        # own report and never overwrite it or any older run.
        if not (ROOT / "REPORT.md").exists():
            text_file(ROOT / "REPORT.md", report(out, summary, machine, inventory_records, statuses, learn, str(out.relative_to(ROOT))+"/"))
        print(json.dumps({"run": str(out), "approved_groups": len(groups), "resolution_submissions": summary["valid_draft_resolutions"],
                          "full_self_review_complete": summary["full_self_review_complete"], "real_model_predictions": len(predictions),
                          "report": str(ROOT / "REPORT.md"), "run_report": str(out / "REPORT.md")}, indent=2))
    except Exception as exc:
        log(out, "pipeline", "failed", error_type=type(exc).__name__, error=str(exc))
        dump(out / "failure.json", {"error_type": type(exc).__name__, "error": str(exc), "command": command})
        seal(out)
        print(json.dumps({"run": str(out), "status": "failed", "error": str(exc)}), file=sys.stderr)
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run", help="Read-only audit, approved dataset, inventory, gated inference and report")
    p.add_argument("--config", type=Path, default=ROOT.parents[1]/"config.yaml")
    p.add_argument("--models", type=Path, default=ROOT/"configs/models.yaml")
    p.add_argument("--offline-metadata", action="store_true")
    p = sub.add_parser("verify", help="Verify a sealed run without modifying it")
    p.add_argument("run", type=Path)
    args = parser.parse_args()
    if args.command == "run":
        run(args)
    else:
        verified = verify_seal(args.run)
        print(json.dumps({"artifact_id": verified["artifact_id"], "verified_files": len(verified["files"])}))


if __name__ == "__main__":
    main()
