from __future__ import annotations

import copy
import json
from pathlib import Path

from .annotations import check_content, choice, content_hash, select_annotation
from .io import IntegrityError, digest, file_hash, now, read_json, read_jsonl, unique_dir, write_json
from .prepare import task_data
from .service import api, ensure_storage, form, native_tasks, rest


def revision(cfg, gid, value_hash):
    path = cfg.state_root / "revisions.json"
    state = read_json(path, {})
    versions = state.setdefault(gid, [])
    # A revision identifies immutable content. An exact return to an old content hash
    # references that historical revision rather than assigning the same number anew.
    for item in versions:
        if item["hash"] == value_hash:
            return item["revision"]
    versions.append({"revision": len(versions) + 1, "hash": value_hash, "seen_at": now()})
    write_json(path, state)
    return versions[-1]["revision"]


def verify_task(cfg, task, candidate, review=False):
    gid = task["data"]["group_id"]
    obs = read_json(cfg.canonical / "observations" / (gid + ".json"))
    if obs is None:
        raise IntegrityError("Unknown canonical group: " + gid)
    expected = task_data(cfg, obs, candidate)
    actual = dict(task["data"])
    if review:
        actual.pop("review_reference", None)
        actual.pop("checkpoint_id", None)
        actual.pop("source_annotation_id", None)
        actual.pop("source_revision_hash", None)
        actual.pop("comparison_html", None)
        actual.pop("pilot_session_id", None)
        expected.pop("review_reference", None)
    if actual != expected:
        raise IntegrityError("Task data/source binding changed: " + gid)
    return obs


def checkpoint(cfg, pilot_resolution=None):
    manifest = cfg.verify_manifest()
    candidates = {c["group_id"]: c for c in read_jsonl(cfg.canonical / "candidates.jsonl")}
    state = cfg.state()
    if pilot_resolution is None and state.get("active_pilot_session"):
        from .pilot_review import resolution_records
        pilot_resolution = resolution_records(cfg, state["active_pilot_session"])
    out = unique_dir(cfg.checkpoints_root, "checkpoint")
    initial, reviews, versions = [], [], {}
    for queue, meta in state["initial"].items():
        tasks = native_tasks(cfg, meta["project_id"])
        for task in tasks:
            gid = task["data"].get("group_id")
            if gid not in candidates:
                raise IntegrityError("Unrecognized initial task: " + str(gid))
            verify_task(cfg, task, candidates[gid])
            try:
                ann = select_annotation(task)
                h = content_hash(ann["result"], task["data"]["source_binding_hash"])
                versions[gid] = {"annotation_id": ann["id"], "hash": h, "revision": revision(cfg, gid, h)}
            except ValueError as exc:
                versions[gid] = {"error": str(exc)}
        initial.append({"queue": queue, "project_id": meta["project_id"], "tasks": tasks})
    for key, meta in state["reviews"].items():
        tasks = native_tasks(cfg, meta["project_id"])
        for task in tasks:
            gid = task["data"].get("group_id")
            if gid not in candidates:
                raise IntegrityError("Unrecognized review task: " + str(gid))
            verify_task(cfg, task, candidates[gid], review=True)
            if meta.get("pilot_session_id"):
                link = meta["tasks"].get(gid, {})
                if digest(task["data"]) != link.get("review_data_hash"):
                    raise IntegrityError("Pilot review comparison/source data changed: " + gid)
        reviews.append({"review_key": key, **meta, "tasks_native": tasks})
    for name, value in [("ls_initial.json", initial), ("ls_reviews.json", reviews), ("source_manifest.json", manifest),
                        ("projects_state.json", state), ("revisions.json", versions), ("candidates.json", list(candidates.values())),
                        ("split_grouping_manifest.json", read_jsonl(cfg.canonical / "split_grouping_manifest.jsonl")),
                        ("config_snapshot.json", cfg.values)]:
        write_json(out / name, value, immutable=True)
    reconciliations = []
    for meta in state.get("pilot_sessions", {}).values():
        from .pilot_review import load_session
        session_path, session = load_session(meta["path"])
        progress = read_json(session_path / "progress.json", {})
        reconciliations.append({"session": session, "progress": progress,
                               "tasks_native": native_tasks(cfg, progress["project_id"]) if progress.get("project_id") else []})
    if reconciliations:
        write_json(out / "ls_reconciliations.json", reconciliations, immutable=True)
    if pilot_resolution is not None:
        from .pilot_review import validated_proof
        by_gid = {t["data"]["group_id"]: t for pr in initial for t in pr["tasks"]}
        for gid, proof in pilot_resolution["records"].items():
            validated_proof(by_gid[gid], proof)
        write_json(out / "pilot_resolution.json", pilot_resolution, immutable=True)
    record = {"created_at": now(), "format": "checkpoint-v1", "source_manifest_id": manifest["manifest_id"],
              "files": {p.name: file_hash(p) for p in sorted(out.iterdir()) if p.is_file()}}
    record["checkpoint_id"] = digest(record)
    write_json(out / "checkpoint_manifest.json", record, immutable=True)
    write_json(cfg.state_root / "latest_checkpoint.json", {"path": str(out), "checkpoint_id": record["checkpoint_id"]})
    return out


def load_checkpoint(cfg, path):
    p = Path(path).resolve()
    meta = read_json(p / "checkpoint_manifest.json")
    if meta is None or meta.get("checkpoint_id") != digest({k: v for k, v in meta.items() if k != "checkpoint_id"}):
        raise IntegrityError("Checkpoint manifest hash mismatch or incomplete checkpoint")
    for name, sha in meta["files"].items():
        if Path(name).name != name or not (p / name).is_file() or file_hash(p / name) != sha:
            raise IntegrityError("Checkpoint file hash mismatch: " + name)
    cfg.verify_manifest(read_json(p / "source_manifest.json"))
    return p, meta


def make_review_tasks(cfg, path, pilot=False):
    p, cp = load_checkpoint(cfg, path)
    if pilot:
        from .pilot_review import make_pilot_review_tasks
        return make_pilot_review_tasks(cfg, p, cp)
    key = cp["checkpoint_id"]
    state = cfg.state()
    client = api(cfg)
    if key not in state["reviews"]:
        title = ("TEST ONLY · synthetic_demo · " if cfg.values.get("test_fixture_runtime") else "") + "AndroidControl · 复核 · " + key[:12]
        matches = [pr for pr in client.projects.list() if pr.title == title]
        if len(matches) > 1:
            raise IntegrityError("Multiple review projects match the checkpoint")
        pr = matches[0] if matches else client.projects.create(title=title, label_config=form(True), maximum_annotations=1, sampling="Sequential sampling",
                                                               description="固定 checkpoint 的人工复核；预填不是审核结果。")
        state["reviews"][key] = {"project_id": pr.id, "checkpoint_path": str(p), "checkpoint_id": key, "created_at": now(), "tasks": {}}
        cfg.save_state(state)
    review = state["reviews"][key]
    ensure_storage(cfg, review["project_id"])
    versions = read_json(p / "revisions.json")
    candidates = {c["group_id"]: c for c in read_json(p / "candidates.json")}
    current_candidates = {c["group_id"]: c for c in read_jsonl(cfg.canonical / "candidates.jsonl")}
    existing = {}
    for t in client.tasks.list(project=review["project_id"], fields="all"):
        gid = t.data.get("group_id")
        if gid in existing:
            raise IntegrityError("Duplicate review group: " + gid)
        existing[gid] = t
    created, excluded = 0, []
    for project in read_json(p / "ls_initial.json"):
        for task in project["tasks"]:
            gid = task["data"]["group_id"]
            try:
                if current_candidates.get(gid, {}).get("exact_train_test_conflict"):
                    raise ValueError("current_exact_train_test_conflict")
                ann = select_annotation(task)
                obs = verify_task(cfg, task, candidates[gid])
                check_content(obs, candidates[gid], ann["result"], language=choice(ann["result"], "language"))
            except ValueError as exc:
                excluded.append({"group_id": gid, "reason": str(exc)})
                continue
            ver = versions[gid]
            link = {"source_annotation_id": ann["id"], "source_revision_hash": ver["hash"], "source_revision": ver["revision"],
                    "source_task_id": task["id"], "source_annotator": user_id(ann), "checkpoint_id": key}
            data = copy.deepcopy(task["data"])
            data.update(checkpoint_id=key, source_annotation_id=ann["id"], source_revision_hash=ver["hash"],
                        review_reference=f"checkpoint {key[:12]} · annotation {ann['id']} · revision {ver['revision']} · hash {ver['hash']}。同一人复核选 self_review。")
            if gid in existing:
                if existing[gid].data != data:
                    raise IntegrityError("Existing review task binding differs: " + gid)
                task_id = existing[gid].id
            else:
                # Native predictions are only LS's editable prefill container, supplied by humans,
                # not a model. A separate blank review_decision prevents automatic approval.
                result = rest(cfg, "POST", f"/api/projects/{review['project_id']}/import", json=[{"data": data, "predictions": [{"model_version": "human_checkpoint_prefill", "result": ann["result"]}]}], params={"return_task_ids": "true"})
                ids = result.get("task_ids")
                if not ids or len(ids) != 1:
                    raise ValueError("Import response missing exactly one task_id; rerun to reconcile by group_id")
                task_id = ids[0]
                created += 1
            review["tasks"][gid] = {**link, "review_task_id": task_id}
            cfg.save_state(state)
    write_json(cfg.state_root / ("review-excluded-" + key[:12] + ".json"), excluded)
    return {"created": created, "total": len(review["tasks"]), "excluded": len(excluded), "project_id": review["project_id"], "url": f"{cfg.url}/projects/{review['project_id']}/data"}


def user_id(annotation):
    user = annotation.get("completed_by")
    if isinstance(user, dict):
        user = user.get("id")
    if not isinstance(user, int):
        raise ValueError("Annotation lacks a known human user ID")
    return "ls_user:" + str(user)
