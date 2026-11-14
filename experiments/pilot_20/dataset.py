"""Read-only Label Studio audit and approved-only, input-isolated dataset."""
from __future__ import annotations

import copy
import json
import shutil
from collections import Counter
from pathlib import Path

from androidcontrol_annotation.annotations import check_content, choice, content_hash, select_annotation
from androidcontrol_annotation.exporter import collect
from androidcontrol_annotation.io import IntegrityError, read_json, read_jsonl
from androidcontrol_annotation.pilot_review import changed_fields, fingerprint, load_session, saved_annotation, validate_resolution
from androidcontrol_annotation.service import api, native_tasks
from androidcontrol_annotation.workflow import load_checkpoint

from common import dump, jsonl, object_hash, seal, sha256, table, utcnow


def safe_choice(result, name):
    try:
        return choice(result, name, False)
    except ValueError:
        return "malformed"


class ExportContext:
    """Redirect the legacy collector's revision bookkeeping to this run only."""
    def __init__(self, cfg, output):
        self.cfg = cfg
        self.state_root = Path(output)
        self.state_root.mkdir(parents=True)
    def __getattr__(self, name):
        return getattr(self.cfg, name)


def compact_group(group):
    source = group["source"]
    return {"group_id": group["group_id"], "episode_id": source["episode_id"], "step_index": source["step_index"],
            "image_sha256": source["image_sha256"], "image": "images/" + source["image_sha256"] + ".png",
            "width": source["width"], "height": source["height"],
            "variants": [{k: v[k] for k in ("variant_id", "intent_id", "instruction", "text_origin", "source_text_reference")} for v in group["variants"]],
            "targets": {i: {"box_xyxy": group["action_sets"][i][0]["bbox_xyxy_pixels"],
                            "representative_xy": group["action_sets"][i][0]["representative_xy_pixels"],
                            "target_origin": group["action_sets"][i][0]["target_origin"]} for i in ("A", "B")},
            "contrast_type": group["semantics"]["contrast_type"], "review": group["review"]}


def audit_and_prepare(cfg, out):
    out = Path(out)
    audit = out / "audit"
    audit.mkdir()
    state = cfg.state()  # Never save or mutate the source state.
    cfg.verify_manifest()
    dump(audit / "project_registry.json", state)
    projects = []
    for p in api(cfg).projects.list():
        projects.append({"project_id": p.id, "title": p.title, "tasks": native_tasks(cfg, p.id)})
    dump(audit / "live_projects.json", projects)
    initial_id = state["initial"]["protocol_pilot"]["project_id"]
    initial = next(p for p in projects if p["project_id"] == initial_id)
    pilot_ids = set(state["initial"]["protocol_pilot"]["tasks"])
    current = {t["data"]["group_id"]: t for t in initial["tasks"]}
    if set(current) != pilot_ids:
        raise IntegrityError("Pilot task set differs from the project registry")
    checkpoints = []
    for path in cfg.checkpoints_root.iterdir():
        if not path.is_dir() or not (path / "checkpoint_manifest.json").is_file():
            continue
        meta = read_json(path / "checkpoint_manifest.json")
        checkpoints.append({"path": str(path.resolve()), "created_at": meta["created_at"], "checkpoint_id": meta["checkpoint_id"],
                            "has_pilot_resolution": (path / "pilot_resolution.json").is_file()})
    checkpoints.sort(key=lambda c: (c["created_at"], c["checkpoint_id"]))
    dump(audit / "checkpoint_inventory.json", checkpoints)
    if not checkpoints:
        raise ValueError("No checkpoint exists; no approved dataset may be invented")
    latest = checkpoints[-1]
    cp, meta = load_checkpoint(cfg, latest["path"])
    shutil.copytree(cp, audit / "latest_canonical_checkpoint")
    # This copy includes the exact existing checkpoint; original files remain untouched.
    cp_tasks = {t["data"]["group_id"]: t for p in read_json(cp / "ls_initial.json") for t in p["tasks"]}
    cp_reviews = {}
    for project in read_json(cp / "ls_reviews.json"):
        for task in project["tasks_native"]:
            gid = task["data"]["group_id"]
            cp_reviews.setdefault(gid, []).append((project, task))
    resolved, drift = {}, []
    for registry in state.get("pilot_sessions", {}).values():
        path, session = load_session(registry["path"])
        if session.get("format") == "pilot-source-reconciliation-v2":
            # Historical draft proofs are audited against their original session below.
            # The explicit current-source association is verified by collect().
            continue
        progress = read_json(path / "progress.json", {})
        dump(audit / ("session-" + session["session_id"][:12] + ".json"), {"session": session, "progress": progress})
        working = next((p for p in projects if p["project_id"] == progress.get("project_id")), None)
        working_tasks = {t["id"]: t for t in working["tasks"]} if working else {}
        for old in session["original_tasks"]:
            gid = old["data"]["group_id"]
            now = current[gid]
            if fingerprint(old) != fingerprint(now):
                a, b = saved_annotation(old), saved_annotation(now)
                drift.append({"group_id": gid, "task_id": old["id"], "annotation_id": b["id"],
                              "old_fingerprint": fingerprint(old), "current_fingerprint": fingerprint(now),
                              "old_content_hash": content_hash(a["result"], old["data"]["source_binding_hash"]),
                              "current_content_hash": content_hash(b["result"], now["data"]["source_binding_hash"]),
                              "changed_fields": changed_fields(a["result"], b["result"]),
                              "frozen_draft_ids": [d["id"] for d in old.get("drafts", [])],
                              "current_draft_ids": [d["id"] for d in now.get("drafts", [])]})
            if old["id"] not in session["draft_task_ids"]:
                continue
            link = progress.get("tasks", {}).get(str(old["id"]), {})
            try:
                proof = validate_resolution(old, working_tasks[link["task_id"]], link["data_hash"])
                resolved[gid] = {"valid_against_frozen_original": True, "current_source_matches_frozen_original": fingerprint(old) == fingerprint(now),
                                 "project_id": progress["project_id"], "task_id": link["task_id"],
                                 "annotation_id": proof["working_annotation_id"], "decision": proof["decision"],
                                 "result_hash": proof["result_hash"],
                                 "content_hash": content_hash(proof["result"], old["data"]["source_binding_hash"]),
                                 "proof": proof, "approval": False}
            except (ValueError, KeyError) as exc:
                resolved[gid] = {"valid_against_frozen_original": False, "error": str(exc), "approval": False}
    dump(audit / "draft_resolutions.json", resolved)
    dump(audit / "source_drift.json", drift)
    # Source drift is evidence for reconciliation, never permission to rebase
    # human approvals or overwrite source annotations.
    all_groups, collection_queue, qa, _, _ = collect(ExportContext(cfg, out / "collector_state"), cp)
    core = [g for g in all_groups if g["group_id"] in pilot_ids and g["review"]["review_type"] == "self_review"]
    valid_ids = {g["group_id"] for g in core}
    collector_errors = {q["group_id"]: q["reason"] for q in collection_queue}
    candidates = {c["group_id"]: c for c in read_jsonl(cfg.canonical / "candidates.jsonl")}
    rows, exclusions = [], []
    for gid, task in sorted(current.items(), key=lambda item: item[1]["id"]):
        ann = saved_annotation(task)
        frozen = cp_tasks.get(gid)
        frozen_ann = saved_annotation(frozen) if frozen else None
        reviews = cp_reviews.get(gid, [])
        project, rt = max(reviews, key=lambda x: (x[0]["created_at"], x[0]["project_id"])) if reviews else (None, None)
        ra = None
        if rt:
            try:
                ra = select_annotation(rt)
            except ValueError:
                pass
        resolution = resolved.get(gid, {})
        reference_result = resolution.get("proof", {}).get("result", ann["result"])
        structural = "passed"
        try:
            obs = read_json(cfg.canonical / "observations" / (gid+".json"))
            check_content(obs, candidates[gid], reference_result, language=safe_choice(reference_result, "language"))
        except ValueError as exc:
            structural = str(exc)
        reasons = []
        if gid not in valid_ids:
            reasons.append(collector_errors.get(gid, "not_approved_self_review"))
            if not ra:
                reasons.append("no_frozen_human_self_review_submission")
            elif safe_choice(ra["result"], "review_type") != "self_review":
                reasons.append("not_self_review")
            if safe_choice(ann["result"], "status") == "rejected":
                reasons.append("source_annotation_rejected")
            if structural != "passed":
                reasons.append("working_content_check:"+structural)
            if resolution.get("valid_against_frozen_original") and not latest["has_pilot_resolution"]:
                reasons.append("draft_resolution_not_in_canonical_checkpoint")
            exclusions.append({"group_id": gid, "source_task_id": task["id"], "reasons": list(dict.fromkeys(reasons))})
        rows.append({"group_id": gid, "source_project_id": initial_id, "source_task_id": task["id"], "source_annotation_id": ann["id"],
                     "episode_id": obs["source"]["episode_id"], "step_index": obs["source"]["step_index"], "image_sha256": obs["source"]["image_sha256"],
                     "source_content_hash": content_hash(ann["result"], task["data"]["source_binding_hash"]),
                     "source_updated_at": ann.get("updated_at"), "source_status": safe_choice(ann["result"], "status"),
                     "source_draft_ids": ",".join(str(d["id"]) for d in task.get("drafts", [])),
                     "frozen_source_annotation_id": frozen_ann["id"] if frozen_ann else None,
                     "frozen_source_content_hash": content_hash(frozen_ann["result"], frozen["data"]["source_binding_hash"]) if frozen_ann else None,
                     "resolution_project_id": resolution.get("project_id"), "resolution_task_id": resolution.get("task_id"),
                     "resolution_annotation_id": resolution.get("annotation_id"), "resolution_content_hash": resolution.get("content_hash"),
                     "resolution_valid_against_frozen_original": resolution.get("valid_against_frozen_original", False),
                     "review_project_id": project["project_id"] if project else None, "review_task_id": rt["id"] if rt else None,
                     "review_annotation_id": ra["id"] if ra else None,
                     "review_decision": safe_choice(ra["result"], "review_decision") if ra else "awaiting_review",
                     "review_type": safe_choice(ra["result"], "review_type") if ra else None,
                     "working_content_check": structural, "primary_eligible": gid in valid_ids,
                     "exclusion_reasons": " | ".join(dict.fromkeys(reasons))})
    table(audit / "status_by_group.csv", rows, ["group_id", "source_task_id", "primary_eligible", "exclusion_reasons"])
    jsonl(audit / "exclusions.jsonl", exclusions)
    dump(audit / "collector_qa.json", qa)
    data = out / "dataset"
    (data / "images").mkdir(parents=True)
    compact = []
    for group in core:
        g = compact_group(group)
        src = cfg.data_root / group["source"]["image_relpath"]
        if sha256(src) != g["image_sha256"]:
            raise IntegrityError("Image checksum mismatch")
        dest = data / g["image"]
        if not dest.exists():
            shutil.copyfile(src, dest)
        compact.append(g)
    jsonl(data / "groups.evaluator_only.jsonl", compact)
    inputs, gt = [], []
    for group in compact:
        for v in group["variants"]:
            eid = group["group_id"] + ":" + v["variant_id"]
            inputs.append({"example_id": eid, "input": {"raw_screenshot": group["image"], "current_instruction": v["instruction"]}})
            gt.append({"example_id": eid, "group_id": group["group_id"], "variant_id": v["variant_id"], "intent_id": v["intent_id"],
                       "target": group["targets"][v["intent_id"]], "image_sha256": group["image_sha256"]})
    jsonl(data / "model_inputs.jsonl", inputs)
    jsonl(data / "ground_truth.evaluator_only.jsonl", gt)
    summary = {"audited_at": utcnow(), "source_project_id": initial_id, "pilot_groups": len(current),
               "approved_self_review_groups": len(core), "core_instructions": len(inputs),
               "source_status_counts": dict(Counter(r["source_status"] for r in rows)),
               "human_review_decision_counts": dict(Counter(r["review_decision"] for r in rows)),
               "full_self_review_project_exists": any(len(p.get("tasks", {})) == len(current) for p in state["reviews"].values()),
               "full_self_review_complete": len(rows) == 20 and all(r["review_annotation_id"] is not None and r["review_type"] == "self_review" for r in rows),
               "valid_draft_resolutions": sum(r.get("valid_against_frozen_original", False) for r in resolved.values()),
               "resolution_annotation_ids": sorted(r["annotation_id"] for r in resolved.values() if r.get("valid_against_frozen_original")),
               "source_drift_task_ids": sorted({d["task_id"] for d in drift}),
               "latest_canonical_checkpoint": latest,
               "latest_checkpoint_with_resolutions": next((c for c in reversed(checkpoints) if c["has_pilot_resolution"]), None),
               "excluded_groups": len(exclusions), "synthetic_projects_excluded": [p["project_id"] for p in projects if "synthetic_demo" in p["title"]],
               "canonical_checkpoint_writes": 0, "label_studio_writes": 0,
               "source_preservation": "Current and frozen source differences recorded; this experiment made no annotation changes."}
    dump(audit / "summary.json", summary)
    seal(audit)
    dataset_meta = {"format": "pilot-approved-self-review-v1", "approved_groups": len(compact), "examples": len(inputs),
                    "checkpoint_path": str(cp), "checkpoint_id": meta["checkpoint_id"],
                    "input_keys": ["raw_screenshot", "current_instruction"], "labels_are_evaluator_only": True,
                    "audit_manifest_id": read_json(audit / "artifact_manifest.json")["artifact_id"],
                    "group_ids": sorted(valid_ids), "excluded_groups": len(exclusions)}
    dataset_meta["dataset_id"] = object_hash(dataset_meta)
    dump(data / "dataset_manifest.json", dataset_meta)
    seal(data)
    return compact, summary
