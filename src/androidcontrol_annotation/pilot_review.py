"""Explicit human draft reconciliation; original projects are read-only inputs.

Reference displays and proposals never become editable prefill implicitly. All
decisions live in separate native Label Studio annotations and sealed snapshots.
"""
from __future__ import annotations

import copy
import html
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from .annotations import choice, content_hash, select_annotation
from .io import IntegrityError, digest, now, read_json, unique_dir, write_json
from .service import api, ensure_storage, form, native_tasks, rest

DRAFT_TASKS = (4, 5, 9, 13)
PRIORITY = (4, 7, 11, 13, 14, 19, 1, 6, 5, 9)
EXTRA_CONTROLS = {"resolution_decision", "resolution_confirmed", "proposal_disposition", "proposal_response", "source_version_decision", "rejection_override", "rejection_evidence"}


def clean_result(result):
    return [copy.deepcopy(r) for r in result if r.get("from_name") not in EXTRA_CONTROLS
            and not r.get("from_name", "").startswith("reference_")]


def result_fields(result):
    """Stable field values, including whitespace, geometry and workflow status."""
    out = {}
    for r in clean_result(result):
        row = {k: r[k] for k in ("to_name", "type", "value", "original_width", "original_height", "image_rotation") if k in r}
        out.setdefault(r["from_name"], []).append(row)
    return {k: sorted(v, key=digest) for k, v in sorted(out.items())}


def changed_fields(saved, draft):
    a, b = result_fields(saved), result_fields(draft)
    return {k: {"saved": a.get(k), "draft": b.get(k)} for k in sorted(a.keys() | b.keys()) if a.get(k) != b.get(k)}


def fingerprint(task):
    def records(rows, keys):
        return sorted([{k: r.get(k) for k in keys} for r in rows], key=digest)
    return digest({"id": task["id"], "data": task["data"],
                   "annotations": records(task.get("annotations", []), ("id", "result", "updated_at", "was_cancelled", "last_action", "completed_by")),
                   "drafts": records(task.get("drafts", []), ("id", "result", "updated_at", "annotation", "user"))})


def saved_annotation(task):
    # Only used to display an unresolved version, or with a validated human proof.
    return select_annotation({**task, "drafts": []})


def _pre(value):
    return '<pre style="white-space:pre-wrap;overflow-wrap:anywhere;margin:4px">' + html.escape(json.dumps(value, ensure_ascii=False, indent=2)) + '</pre>'


def _table(left, right, left_title, right_title, only_changed=False):
    rows = ['<table style="width:100%;border-collapse:collapse;table-layout:fixed"><thead><tr><th>Field</th><th>' + html.escape(left_title) + '</th><th>' + html.escape(right_title) + '</th></tr></thead><tbody>']
    for k in sorted(left.keys() | right.keys()):
        changed = left.get(k) != right.get(k)
        if only_changed and not changed:
            continue
        style = 'background:#fff2cc;' if changed else ''
        rows.append('<tr style="' + style + '"><td style="border:1px solid #ccc;padding:8px">' + html.escape(k) + '</td><td style="border:1px solid #ccc">' + _pre(left.get(k)) + '</td><td style="border:1px solid #ccc">' + _pre(right.get(k)) + '</td></tr>')
    return ''.join(rows) + '</tbody></table>'


def comparison_html(task, proposal=None, resolved=None):
    ann = saved_annotation(task)
    drafts = sorted(task.get("drafts", []), key=lambda d: (d.get("updated_at", ""), d["id"]))
    h = '<div style="font:14px/1.5 system-ui;color:#18212f"><h2>Original task ' + str(task["id"]) + ' · saved annotation ' + str(ann["id"]) + '</h2>'
    h += '<p>Saved at ' + html.escape(ann.get("updated_at", "")) + '. Project 1 stays unchanged. Yellow cells show exact differences; JSON preserves whitespace (\\t means a tab).</p>'
    if drafts:
        for d in drafts:
            newer = d.get("updated_at", "") > ann.get("updated_at", "")
            h += '<h3>Native draft ' + str(d["id"]) + ' · ' + html.escape(d.get("updated_at", "")) + ' · ' + ('NEWER' if newer else 'not newer') + '</h3>'
            h += _table(result_fields(ann["result"]), result_fields(d["result"]), 'Current saved annotation', 'Native draft', only_changed=True)
        h += '<p>Recommended action: inspect the differences, choose keep_saved / use_native_draft / manual_edit below, then Submit a working copy. Nothing is merged automatically.</p>'
    else:
        h += '<p>No native draft exists. The saved annotation may itself have status=draft. Inspect it and explicitly submit your working copy; keep_saved preserves it exactly, manual_edit records changes.</p>'
    if resolved:
        h += '<h3>Your submitted reconciliation versus original</h3>' + _table(result_fields(ann["result"]), result_fields(resolved), 'Original', 'Human working copy', only_changed=True)
    if proposal:
        h += '<h3>Audit suggestion · awaiting your judgment</h3><p>' + html.escape(proposal["proposal"]) + '</p><p>Issue codes: ' + html.escape(', '.join(proposal["issue_codes"])) + '</p>'
    else:
        h += '<h3>No edit proposed by audit</h3><p>Inspect this sample yourself. Audit Keep does not approve a task.</p>'
    h += '<details><summary>Full original / newest native draft (all exact fields)</summary>'
    h += _table(result_fields(ann["result"]), result_fields(drafts[-1]["result"]) if drafts else {}, 'Original', 'Newest native draft (null if absent)')
    return h + '</details></div>'


def comparison_form(resolution=False):
    root = ET.fromstring(form(not resolution))
    # Sticky images can overlap the controls when LS's side panels narrow the
    # editor. The pilot form uses normal document flow at all window widths.
    for view in root.iter("View"):
        if "position:sticky" in view.get("style", ""):
            view.set("style", "flex:1; min-width:300px;")
    intro = ET.fromstring('''<View>
      <Header value="Pilot · 人工草稿确认工作副本；原项目与草稿保留" size="2"/>
      <HyperText name="comparison" value="$comparison_html" inline="true" selectionEnabled="false" clickableLinks="true"/>
      <View style="display:flex;gap:24px;flex-wrap:wrap">
        <View style="flex:1;min-width:300px"><Header value="原始已保存框点（只读）"/>
          <Image name="reference_original_screen" value="$image" maxHeight="540" zoom="true" rotateControl="false"/>
          <RectangleLabels name="reference_original_boxes" toName="reference_original_screen"><Label value="A_target" background="#2563eb"/><Label value="B_target" background="#dc2626"/></RectangleLabels>
          <KeyPointLabels name="reference_original_points" toName="reference_original_screen"><Label value="A_click" background="#2563eb"/><Label value="B_click" background="#dc2626"/></KeyPointLabels>
        </View>
        <View style="flex:1;min-width:300px"><Header value="审计框示例（只读，尚未采用；其余框点沿用原值）"/>
          <Image name="reference_proposed_screen" value="$image" maxHeight="540" zoom="true" rotateControl="false"/>
          <RectangleLabels name="reference_proposed_boxes" toName="reference_proposed_screen"><Label value="A_target" background="#2563eb"/><Label value="B_target" background="#dc2626"/></RectangleLabels>
          <KeyPointLabels name="reference_proposed_points" toName="reference_proposed_screen"><Label value="A_click" background="#2563eb"/><Label value="B_click" background="#dc2626"/></KeyPointLabels>
        </View>
      </View>
    </View>''')
    root.insert(0, intro)
    if resolution:
        controls = ET.fromstring('''<View>
          <Header value="草稿决策：只保存到此工作副本；不是批准。编辑字段后请选 manual_edit。"/>
          <Choices name="resolution_decision" toName="screen" choice="single-radio" required="true"><Choice value="keep_saved"/><Choice value="use_native_draft"/><Choice value="manual_edit"/></Choices>
          <Header value="keep_saved = 下方内容完全保持原提交；use_native_draft = 请手动采用草稿所有差异。任何部分采用或改动选 manual_edit。" size="5"/>
          <Choices name="resolution_confirmed" toName="screen" choice="single-radio" required="true"><Choice value="I_have_reviewed_and_submit_this_working_copy"/></Choices>
        </View>''')
    else:
        # A single allowed choice, still requiring an explicit human selection.
        for choices in root.iter("Choices"):
            if choices.get("name") == "review_type":
                for child in list(choices):
                    if child.get("value") != "self_review":
                        choices.remove(child)
            if choices.get("name") in {"review_type", "review_decision"}:
                choices.set("required", "true")
        controls = ET.fromstring('''<View>
          <Header value="逐条审阅建议后记录：接受 / 修改 / 拒绝建议；无建议也须独立检查。"/>
          <Choices name="proposal_disposition" toName="screen" choice="single-radio" required="true"><Choice value="accept"/><Choice value="modify"/><Choice value="reject"/><Choice value="no_proposal_checked"/></Choices>
          <Header value="决定理由、实际改动及来源说明（task 7 请逐句说明 AI 起草 / 人工修改 / 最终核对）"/>
          <TextArea name="proposal_response" toName="screen" editable="true" transcription="true" maxSubmissions="1" rows="3" required="true"/>
        </View>''')
    root.insert(1, controls)
    return ET.tostring(root, encoding="unicode")


def reference_geometry(result, prefix, task_id, proposed=False):
    out = []
    examples = {4: {"A_target": [20, 840, 900, 1000], "B_target": [20, 1040, 900, 1210]},
                11: {"A_target": [100, 1250, 430, 1500]}}
    for i, original in enumerate(result):
        if original.get("from_name") not in {"target_boxes", "target_points"}:
            continue
        r = copy.deepcopy(original)
        is_box = r["from_name"] == "target_boxes"
        r.update(id=f"{prefix}_{i}", from_name=prefix + ("_boxes" if is_box else "_points"), to_name=prefix + "_screen", readonly=True)
        if proposed and is_box:
            box = examples.get(task_id, {}).get(r["value"]["rectanglelabels"][0])
            if box:
                w, h = r["original_width"], r["original_height"]
                x1, y1, x2, y2 = box
                r["value"].update(x=100*x1/w, y=100*y1/h, width=100*(x2-x1)/w, height=100*(y2-y1)/h)
        out.append(r)
    return out


def prefill(task, result):
    # Reference layers are display-only; editable content starts from the selected
    # human baseline. Review decisions and semantic checks are never invented.
    original = saved_annotation(task)["result"]
    editable = [r for r in clean_result(result) if r.get("from_name") not in {"review_type", "review_decision"}]
    return editable + reference_geometry(original, "reference_original", task["id"]) + reference_geometry(original, "reference_proposed", task["id"], True)


def load_session(path):
    p = Path(path).resolve()
    session = read_json(p / "session.json")
    if not session or session["session_id"] != digest({k: v for k, v in session.items() if k != "session_id"}):
        raise IntegrityError("Pilot session hash mismatch")
    return p, session


def prepare_draft_review(cfg, checkpoint_path, proposals_path):
    from .workflow import load_checkpoint, verify_task
    cp_path, cp = load_checkpoint(cfg, checkpoint_path)
    proposals = read_json(proposals_path)
    if proposals.get("approved") is not False or any(p.get("apply_automatically") is not False for p in proposals["proposals"]):
        raise IntegrityError("Expected unapproved, non-executable audit proposals")
    frozen = [t for pr in read_json(cp_path / "ls_initial.json") if pr["queue"] == "protocol_pilot" for t in pr["tasks"]]
    state = cfg.state()
    project_id = state["initial"]["protocol_pilot"]["project_id"]
    live = {t["id"]: t for t in native_tasks(cfg, project_id)}
    candidates = {c["group_id"]: c for c in read_json(cp_path / "candidates.json")}
    for t in frozen:
        if t["id"] not in live or fingerprint(t) != fingerprint(live[t["id"]]):
            raise IntegrityError(f"Original task {t['id']} changed since the audit; re-audit before proceeding")
        verify_task(cfg, t, candidates[t["data"]["group_id"]])
    if not set(DRAFT_TASKS).issubset(live):
        raise IntegrityError("Missing pilot draft tasks")
    by_id = {t["id"]: t for t in frozen}
    for proposal in proposals["proposals"]:
        t = by_id[proposal["task_id"]]
        a = saved_annotation(t)
        if a["id"] != proposal["annotation_id"] or content_hash(a["result"], t["data"]["source_binding_hash"]) != proposal["source_content_hash"]:
            raise IntegrityError("Audit proposal source binding mismatch")
    session = {"format": "pilot-human-review-v1", "created_at": now(), "source_project_id": project_id,
               "audited_checkpoint_path": str(cp_path), "audited_checkpoint_id": cp["checkpoint_id"],
               "original_tasks": frozen, "proposals": proposals, "draft_task_ids": list(DRAFT_TASKS)}
    # Recover the same immutable session rather than making another project on rerun.
    session_key = digest({"checkpoint": cp["checkpoint_id"], "proposals": proposals})
    known = state.setdefault("pilot_sessions", {}).get(session_key)
    if known:
        out, session = load_session(known["path"])
    else:
        out = unique_dir(cfg.state_root / "pilot_reviews", "session")
        session["session_id"] = digest(session)
        write_json(out / "session.json", session, immutable=True)
        state["pilot_sessions"][session_key] = {"path": str(out), "session_id": session["session_id"]}
        cfg.save_state(state)
    progress = read_json(out / "progress.json", {"tasks": {}})
    client = api(cfg)
    title = "AndroidControl · pilot 草稿人工确认 · " + session["session_id"][:12]
    if "project_id" not in progress:
        matches = [p for p in client.projects.list() if p.title == title]
        if len(matches) > 1:
            raise IntegrityError("Multiple draft reconciliation projects")
        pr = matches[0] if matches else client.projects.create(title=title, label_config=comparison_form(True), maximum_annotations=1,
                          sampling="Sequential sampling", description="Only a working copy. Submit explicit draft decisions; Project 1 stays unchanged.", show_skip_button=False, show_collab_predictions=True, show_annotation_history=True)
        progress["project_id"] = pr.id
        write_json(out / "progress.json", progress)
    ensure_storage(cfg, progress["project_id"])
    existing = {t["data"]["group_id"]: t for t in native_tasks(cfg, progress["project_id"])}
    proposed = {p["task_id"]: p for p in proposals["proposals"]}
    for tid in DRAFT_TASKS:
        task = by_id[tid]
        gid = task["data"]["group_id"]
        data = {**task["data"], "comparison_html": comparison_html(task, proposed.get(tid)), "pilot_session_id": session["session_id"]}
        if gid in existing:
            if existing[gid]["data"] != data:
                raise IntegrityError("Reconciliation task data changed")
            task_id = existing[gid]["id"]
        else:
            response = rest(cfg, "POST", f"/api/projects/{progress['project_id']}/import", json=[{"data": data,
                "predictions": [{"model_version": "original_saved_working_copy", "result": prefill(task, saved_annotation(task)["result"])}]}], params={"return_task_ids": "true"})
            if len(response.get("task_ids", [])) != 1:
                raise ValueError("Rerun to reconcile incomplete task import")
            task_id = response["task_ids"][0]
        progress["tasks"][str(tid)] = {"task_id": task_id, "data_hash": digest(data), "group_id": gid}
        write_json(out / "progress.json", progress)
    return {"stage": "awaiting_human_draft_decisions", "project_id": progress["project_id"],
            "url": f"{cfg.url}/projects/{progress['project_id']}/data/", "session": str(out),
            "tasks": [{"original_task_id": tid, **progress["tasks"][str(tid)], "url": f"{cfg.url}/projects/{progress['project_id']}/data?task={progress['tasks'][str(tid)]['task_id']}"} for tid in DRAFT_TASKS]}


def validate_resolution(original, working, data_hash):
    from .workflow import user_id
    if digest(working["data"]) != data_hash:
        raise IntegrityError("Reconciliation data/source changed")
    ann = select_annotation(working)  # New native drafts block finalization too.
    decision = choice(ann["result"], "resolution_decision")
    if choice(ann["result"], "resolution_confirmed") != "I_have_reviewed_and_submit_this_working_copy":
        raise ValueError("Missing explicit human confirmation")
    user_id(ann)
    result = clean_result(ann["result"])
    if decision == "keep_saved":
        expected = saved_annotation(original)["result"]
    elif decision == "use_native_draft":
        drafts = original.get("drafts", [])
        if not drafts:
            raise ValueError("No native draft to adopt")
        expected = max(drafts, key=lambda d: (d.get("updated_at", ""), d["id"]))["result"]
    elif decision == "manual_edit":
        expected = result
    else:
        raise ValueError("Unknown resolution decision")
    if result_fields(result) != result_fields(expected):
        raise ValueError("Working copy differs from selected baseline; choose manual_edit or copy the chosen version exactly")
    return {"source_task_id": original["id"], "source_fingerprint": fingerprint(original),
            "working_task": {k: copy.deepcopy(working.get(k, [])) for k in ("id", "data", "annotations", "drafts")}, "working_annotation_id": ann["id"], "decision": decision,
            "result": result, "result_hash": digest(result_fields(result))}


def resolution_records(cfg, session_path):
    out, session = load_session(session_path)
    if session.get("format") == "pilot-source-reconciliation-v2":
        from .source_reconciliation import records
        return records(cfg, session_path)
    progress = read_json(out / "progress.json")
    live = {t["id"]: t for t in native_tasks(cfg, session["source_project_id"])}
    originals = {t["id"]: t for t in session["original_tasks"]}
    for tid, original in originals.items():
        if tid not in live or fingerprint(live[tid]) != fingerprint(original):
            raise IntegrityError(f"Project 1 task {tid} changed; original snapshot no longer matches")
    working = {t["id"]: t for t in native_tasks(cfg, progress["project_id"])}
    records, pending = {}, []
    for tid in session["draft_task_ids"]:
        link = progress["tasks"][str(tid)]
        try:
            record = validate_resolution(originals[tid], working[link["task_id"]], link["data_hash"])
            records[link["group_id"]] = record
        except IntegrityError:
            raise
        except (ValueError, KeyError) as exc:
            pending.append({"original_task_id": tid, "reason": str(exc)})
    if pending:
        raise ValueError("Human draft decisions still required: " + json.dumps(pending, ensure_ascii=False))
    return {"session": session, "progress": {"project_id": progress["project_id"], "tasks": progress["tasks"]}, "records": records}


def validated_proof(task, proof):
    """Validate a frozen proof without trusting live state or discarding drafts."""
    if proof.get("format") == "explicit-source-versions-v1":
        from .source_reconciliation import validate_proof
        return validate_proof(task, proof)
    if proof["source_fingerprint"] != fingerprint(task):
        raise IntegrityError("Human draft proof does not match original revision/drafts")
    checked = validate_resolution(task, proof["working_task"], digest(proof["working_task"]["data"]))
    if checked != proof:
        raise IntegrityError("Human draft resolution proof mismatch")
    return saved_annotation(task)


def make_pilot_review_tasks(cfg, p, cp):
    """The existing make-review-tasks entry point, with an explicit pilot gate."""
    from .workflow import revision, user_id, verify_task
    bundle = read_json(p / "pilot_resolution.json")
    if not bundle:
        raise ValueError("Pilot review requires all four human draft decisions; run advance-pilot-review")
    session = bundle["session"]
    reconciled = session.get("format") == "pilot-source-reconciliation-v2"
    if set(bundle["records"]) != {t["data"]["group_id"] for t in session["original_tasks"] if reconciled or t["id"] in session["draft_task_ids"]}:
        raise IntegrityError("Incomplete human resolution proof set")
    originals = [t for project in read_json(p / "ls_initial.json") if project["queue"] == "protocol_pilot" for t in project["tasks"]]
    if {t["id"]: fingerprint(t) for t in originals} != {t["id"]: fingerprint(t) for t in session["original_tasks"]}:
        raise IntegrityError("Pilot originals differ from the audited session")
    # Validate every proof and source binding before creating any project.
    candidates = {c["group_id"]: c for c in read_json(p / "candidates.json")}
    for task in originals:
        gid = task["data"]["group_id"]
        verify_task(cfg, task, candidates[gid])
        if gid in bundle["records"]:
            validated_proof(task, bundle["records"][gid])
        else:
            select_annotation(task)
    key = cp["checkpoint_id"] + ":pilot"
    state, client = cfg.state(), api(cfg)
    if key not in state["reviews"]:
        title = "AndroidControl · pilot self_review · " + cp["checkpoint_id"][:12]
        matches = [pr for pr in client.projects.list() if pr.title == title]
        if len(matches) > 1:
            raise IntegrityError("Duplicate pilot review projects")
        from .source_reconciliation import form as reconciled_form
        pr = matches[0] if matches else client.projects.create(title=title, label_config=reconciled_form() if reconciled else comparison_form(), maximum_annotations=1,
                sampling="Sequential sampling", show_collab_predictions=True, show_annotation_history=True, show_skip_button=False,
                description="Originals and unapproved audit suggestions shown separately. Human decisions required for every task, including Keep. self_review only.")
        state["reviews"][key] = {"project_id": pr.id, "checkpoint_path": str(p), "checkpoint_id": cp["checkpoint_id"],
                                  "created_at": now(), "pilot_session_id": session["session_id"], "tasks": {}}
        cfg.save_state(state)
    review = state["reviews"][key]
    ensure_storage(cfg, review["project_id"])
    existing = {}
    for task in native_tasks(cfg, review["project_id"]):
        gid = task["data"]["group_id"]
        if gid in existing:
            raise IntegrityError("Duplicate pilot review group")
        existing[gid] = task
    proposals = {x["task_id"]: x for x in session["proposals"]["proposals"]}
    rank = {tid: i for i, tid in enumerate(PRIORITY)}
    created, attention = 0, []
    for task in sorted(originals, key=lambda t: (rank.get(t["id"], len(rank)), t["id"])):
        gid = task["data"]["group_id"]
        proof = bundle["records"].get(gid)
        ann = validated_proof(task, proof) if proof else select_annotation(task)
        h = content_hash(ann["result"], task["data"]["source_binding_hash"])
        ver = revision(cfg, gid, h)
        working = proof["result"] if proof else ann["result"]
        data = {**task["data"], "checkpoint_id": cp["checkpoint_id"], "source_annotation_id": ann["id"],
                "source_revision_hash": h, "pilot_session_id": session["session_id"],
                "review_reference": f"Original task {task['id']} · annotation {ann['id']} · checkpoint {cp['checkpoint_id']} · self_review. Submit each decision explicitly.",
                "comparison_html": comparison_html(task, proposals.get(task["id"]), working if proof else None)}
        if reconciled:
            from .source_reconciliation import comparison
            data["comparison_html"] += comparison(task, proof)
        if gid in existing:
            if existing[gid]["data"] != data:
                raise IntegrityError("Existing pilot review data changed")
            task_id = existing[gid]["id"]
        else:
            response = rest(cfg, "POST", f"/api/projects/{review['project_id']}/import", json=[{"data": data, "predictions": [
                {"model_version": "human_checkpoint_working_copy", "result": prefill(task, working)}]}], params={"return_task_ids": "true"})
            if len(response.get("task_ids", [])) != 1:
                raise ValueError("Rerun to reconcile incomplete pilot import")
            task_id = response["task_ids"][0]
            created += 1
        review["tasks"][gid] = {"review_task_id": task_id, "source_task_id": task["id"], "source_annotation_id": ann["id"],
                                 "source_revision_hash": h, "source_revision": ver, "source_annotator": user_id(ann),
                                 "checkpoint_id": cp["checkpoint_id"], "review_data_hash": digest(data),
                                 "resolution_proof_hash": digest(proof) if proof else None}
        cfg.save_state(state)
        if task["id"] in proposals or task["id"] in PRIORITY:
            attention.append({"original_task_id": task["id"], "review_task_id": task_id,
                              "url": f"{cfg.url}/projects/{review['project_id']}/data?task={task_id}"})
    return {"created": created, "total": len(review["tasks"]), "excluded": 0, "project_id": review["project_id"],
            "url": f"{cfg.url}/projects/{review['project_id']}/data/", "attention": attention}


def advance_pilot_review(cfg, session_path):
    from .workflow import checkpoint, make_review_tasks
    out, _ = load_session(session_path)
    bundle = resolution_records(cfg, session_path)  # No writes before all decisions.
    progress = read_json(out / "progress.json")
    if progress.get("review_checkpoint"):
        p = Path(progress["review_checkpoint"])
        if read_json(p / "pilot_resolution.json") != bundle:
            raise IntegrityError("Reconciliation changed after review checkpoint; create a new session")
    else:
        p = checkpoint(cfg, pilot_resolution=bundle)
        progress["review_checkpoint"] = str(p)
        write_json(out / "progress.json", progress)
    result = make_review_tasks(cfg, p, pilot=True)
    progress["review_project_id"] = result["project_id"]
    write_json(out / "progress.json", progress)
    state = cfg.state()
    state["active_pilot_session"] = str(out)
    cfg.save_state(state)
    return {**result, "checkpoint": str(p), "session": str(out)}


def finish_pilot_review(cfg, session_path):
    from .workflow import checkpoint
    out, session = load_session(session_path)
    progress = read_json(out / "progress.json")
    if not progress.get("review_project_id"):
        raise ValueError("Resolve drafts and advance-pilot-review first")
    initial_bundle = resolution_records(cfg, session_path)
    tasks = native_tasks(cfg, progress["review_project_id"])
    if len(tasks) != len(session["original_tasks"]):
        raise IntegrityError("Review project task count differs from pilot")
    for t in tasks:
        a = select_annotation(t)
        if choice(a["result"], "review_type") != "self_review":
            raise ValueError("Pilot requires self_review")
        if choice(a["result"], "review_decision") not in {"approved", "needs_review", "needs_context", "rejected"}:
            raise ValueError("Missing human review decision")
        disposition = choice(a["result"], "proposal_disposition")
        if disposition not in {"accept", "modify", "reject", "no_proposal_checked"}:
            raise ValueError("Missing proposal disposition")
        from .annotations import text
        from .workflow import user_id
        text(a["result"], "proposal_response")
        gid = t["data"]["group_id"]
        original = next(o for o in session["original_tasks"] if o["data"]["group_id"] == gid)
        if session.get("format") == "pilot-source-reconciliation-v2":
            from .source_reconciliation import validate_review
            validate_review(original, initial_bundle["records"][gid], a)
        if user_id(a) != user_id(saved_annotation(original)):
            raise ValueError("self_review must be submitted by the original annotator")
    bundle = resolution_records(cfg, session_path)
    p = checkpoint(cfg, pilot_resolution=bundle)
    receipt = {"checkpoint": str(p), "review_project_id": progress["review_project_id"], "human_reviewed": len(tasks), "created_at": now()}
    write_json(out / "final_checkpoint.json", receipt)
    return receipt
