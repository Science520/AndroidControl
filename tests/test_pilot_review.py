"""All annotations below are synthetic fixtures in pytest temporary directories."""
import copy
from types import SimpleNamespace

import pytest

from androidcontrol_annotation import pilot_review as pilot
from androidcontrol_annotation import workflow
from androidcontrol_annotation.annotations import content_hash
from androidcontrol_annotation.io import IntegrityError, digest, read_json, read_jsonl, write_json
from androidcontrol_annotation.prepare import prepare, task_data
from conftest import synthetic_shard


def control(name, value):
    key = "text" if name == "proposal_response" else "choices"
    return {"from_name": name, "to_name": "screen", "type": "textarea" if key == "text" else "choices", "value": {key: [value]}}


@pytest.fixture
def pilot_runtime(runtime, annotation_result, monkeypatch):
    write_json(runtime.raw / "objects/splits.json", {"train": [123, 124], "test": [456]})
    for episode in (123, 124):
        prepare(runtime, synthetic_shard(runtime.raw / f"synthetic-{episode}.tfrecord", episode=episode), 1)
    candidates = read_jsonl(runtime.canonical / "candidates.jsonl")[:4]
    assert len(candidates) == 4
    projects = {1: []}
    for tid, c in zip(pilot.DRAFT_TASKS, candidates):
        obs = read_json(runtime.canonical / "observations" / (c["group_id"] + ".json"))
        result = copy.deepcopy(annotation_result)
        if tid == 4:
            next(r for r in result if r["from_name"] == "status")["value"]["choices"] = ["draft"]
        if tid == 13:
            result = [r for r in result if r["from_name"] not in {"semantics", "confidence"}]
        ann = {"id": tid + 20, "result": result, "completed_by": 7, "created_at": "2026-01-01T00:00:00Z", "updated_at": "2026-01-01T00:00:00Z", "last_action": "submitted"}
        draft = {"id": tid + 100, "annotation": ann["id"], "result": copy.deepcopy(annotation_result), "updated_at": "2026-01-01T00:01:00Z", "user": "synthetic"}
        projects[1].append({"id": tid, "data": task_data(runtime, obs, c), "annotations": [ann], "drafts": [] if tid == 9 else [draft]})
    runtime.save_state({"initial": {"protocol_pilot": {"project_id": 1, "tasks": {t["data"]["group_id"]: t["id"] for t in projects[1]}}}, "reviews": {}})
    created = []
    class Projects:
        def list(self):
            return created
        def create(self, **kwargs):
            p = SimpleNamespace(id=len(projects) + 1, **kwargs)
            created.append(p)
            projects[p.id] = []
            return p
    client = SimpleNamespace(projects=Projects())
    def native(cfg, project_id):
        return copy.deepcopy(projects[project_id])
    def rest(cfg, method, path, **kwargs):
        assert method == "POST" and path.endswith("/import"), "No updates or deletes are allowed"
        pid = int(path.split("/")[3])
        assert pid != 1
        ids = []
        for item in kwargs["json"]:
            tid = 1000 + sum(len(tasks) for tasks in projects.values())
            projects[pid].append({"id": tid, **copy.deepcopy(item), "annotations": [], "drafts": []})
            ids.append(tid)
        return {"task_ids": ids}
    monkeypatch.setattr(pilot, "api", lambda cfg: client)
    monkeypatch.setattr(pilot, "native_tasks", native)
    monkeypatch.setattr(workflow, "native_tasks", native)
    monkeypatch.setattr(pilot, "rest", rest)
    monkeypatch.setattr(pilot, "ensure_storage", lambda *args: None)
    cp = workflow.checkpoint(runtime)
    proposals = {"approved": False, "proposals": [{"task_id": t["id"], "annotation_id": t["annotations"][0]["id"],
                  "source_content_hash": content_hash(t["annotations"][0]["result"], t["data"]["source_binding_hash"]),
                  "proposal": "SYNTHETIC TEST ONLY: inspect missing checks", "issue_codes": ["SYNTHETIC_TEST"], "apply_automatically": False} for t in projects[1]]}
    path = runtime.state_root / "synthetic-proposals.json"
    write_json(path, proposals)
    return runtime, projects, cp, path


def test_exact_diff_and_reference_prefill(annotation_result):
    draft = copy.deepcopy(annotation_result)
    draft.append({"from_name": "notes", "to_name": "screen", "type": "textarea", "value": {"text": ["line\t"]}})
    assert set(pilot.changed_fields(annotation_result, draft)) == {"notes"}
    task = {"id": 4, "annotations": [{"id": 6, "result": annotation_result}], "drafts": []}
    result = pilot.prefill(task, annotation_result)
    assert pilot.result_fields(result) == pilot.result_fields(annotation_result)
    assert content_hash(result, "binding") == content_hash(annotation_result, "binding")
    assert all(r["readonly"] for r in result if r["from_name"].startswith("reference_"))
    assert not any(r["from_name"] in {"review_decision", "review_type", "resolution_decision"} for r in result)


def submit_resolutions(projects, prepared):
    for task in projects[prepared["project_id"]]:
        result = copy.deepcopy(task["predictions"][0]["result"])
        result += [control("resolution_decision", "keep_saved"), control("resolution_confirmed", "I_have_reviewed_and_submit_this_working_copy")]
        task["annotations"] = [{"id": task["id"] + 1000, "result": result, "completed_by": 7, "created_at": "2026-01-02T00:00:00Z", "updated_at": "2026-01-02T00:00:00Z", "last_action": "submitted"}]


def test_human_gate_idempotency_and_original_preservation(pilot_runtime):
    cfg, projects, cp, proposals = pilot_runtime
    original = copy.deepcopy(projects[1])
    original_cp_hash = digest(read_json(cp / "checkpoint_manifest.json"))
    prepared = pilot.prepare_draft_review(cfg, cp, proposals)
    assert len(projects[prepared["project_id"]]) == 4
    assert pilot.prepare_draft_review(cfg, cp, proposals)["project_id"] == prepared["project_id"]
    before = set(projects)
    with pytest.raises(ValueError, match="Human draft decisions"):
        pilot.advance_pilot_review(cfg, prepared["session"])
    assert set(projects) == before
    assert cfg.state()["reviews"] == {}
    # Direct make-review-tasks pilot mode cannot skip the human gate.
    with pytest.raises(ValueError, match="requires all four"):
        workflow.make_review_tasks(cfg, cp, pilot=True)
    submit_resolutions(projects, prepared)
    advanced = pilot.advance_pilot_review(cfg, prepared["session"])
    assert advanced["total"] == 4 and advanced["excluded"] == 0
    assert advanced["project_id"] != prepared["project_id"]
    assert len(projects) == 3
    review_tasks = projects[advanced["project_id"]]
    for task in review_tasks:
        assert not task["annotations"]
        assert not any(r["from_name"] in {"review_decision", "review_type", "proposal_disposition"} for r in task["predictions"][0]["result"])
    assert pilot.advance_pilot_review(cfg, prepared["session"])["created"] == 0
    assert projects[1] == original
    assert digest(read_json(cp / "checkpoint_manifest.json")) == original_cp_hash
    with pytest.raises(ValueError, match="unannotated"):
        pilot.finish_pilot_review(cfg, prepared["session"])
    for task in review_tasks:
        result = copy.deepcopy(task["predictions"][0]["result"])
        result += [control("review_type", "self_review"), control("review_decision", "needs_review"),
                   control("proposal_disposition", "modify"), control("proposal_response", "SYNTHETIC TEST: human leaves this unresolved")]
        task["annotations"] = [{"id": task["id"] + 2000, "result": result, "completed_by": 7, "created_at": "2026-01-03T00:00:00Z", "updated_at": "2026-01-03T00:00:00Z", "last_action": "submitted"}]
    final = pilot.finish_pilot_review(cfg, prepared["session"])
    workflow.load_checkpoint(cfg, final["checkpoint"])
    assert final["human_reviewed"] == 4
    assert read_json(final["checkpoint"] + "/ls_reconciliations.json")
    assert projects[1] == original


def test_resolution_decision_must_match_actual_content(pilot_runtime):
    cfg, projects, cp, proposals = pilot_runtime
    prepared = pilot.prepare_draft_review(cfg, cp, proposals)
    submit_resolutions(projects, prepared)
    task = projects[prepared["project_id"]][0]
    result = task["annotations"][0]["result"]
    next(r for r in result if r["from_name"] == "instruction_a1")["value"]["text"] = ["SYNTHETIC changed field"]
    with pytest.raises(ValueError, match="manual_edit"):
        pilot.advance_pilot_review(cfg, prepared["session"])
    next(r for r in result if r["from_name"] == "resolution_decision")["value"]["choices"] = ["manual_edit"]
    bundle = pilot.resolution_records(cfg, prepared["session"])
    proof = next(v for v in bundle["records"].values() if v["source_task_id"] == 4)
    assert proof["decision"] == "manual_edit"
    # A draft in the working project remains a blocker as well.
    task["drafts"] = [{"id": 9999, "result": []}]
    with pytest.raises(ValueError, match="saved_draft_present"):
        pilot.advance_pilot_review(cfg, prepared["session"])


def test_original_drift_and_forged_proof_fail_closed(pilot_runtime):
    cfg, projects, cp, proposals = pilot_runtime
    prepared = pilot.prepare_draft_review(cfg, cp, proposals)
    submit_resolutions(projects, prepared)
    bundle = pilot.resolution_records(cfg, prepared["session"])
    original = projects[1][0]
    proof = bundle["records"][original["data"]["group_id"]]
    forged = copy.deepcopy(proof)
    forged["result"] = []
    with pytest.raises(IntegrityError, match="proof mismatch"):
        pilot.validated_proof(original, forged)
    original["drafts"][0]["updated_at"] = "2026-02-01T00:00:00Z"
    with pytest.raises(IntegrityError, match="Project 1 task"):
        pilot.advance_pilot_review(cfg, prepared["session"])
    with pytest.raises(IntegrityError, match="changed since"):
        pilot.prepare_draft_review(cfg, cp, proposals)


def test_native_draft_is_only_adopted_by_matching_human_submission(pilot_runtime):
    cfg, projects, cp, proposals = pilot_runtime
    prepared = pilot.prepare_draft_review(cfg, cp, proposals)
    submit_resolutions(projects, prepared)
    task = projects[prepared["project_id"]][-1]  # task 13: missing checks in saved copy
    result = task["annotations"][0]["result"]
    next(r for r in result if r["from_name"] == "resolution_decision")["value"]["choices"] = ["use_native_draft"]
    with pytest.raises(ValueError, match="differs from selected baseline"):
        pilot.resolution_records(cfg, prepared["session"])
    original = projects[1][-1]
    task["annotations"][0]["result"] = pilot.prefill(original, original["drafts"][0]["result"]) + [
        control("resolution_decision", "use_native_draft"), control("resolution_confirmed", "I_have_reviewed_and_submit_this_working_copy")]
    assert pilot.resolution_records(cfg, prepared["session"])["records"][task["data"]["group_id"]]["decision"] == "use_native_draft"
    no_draft = projects[prepared["project_id"]][2]
    next(r for r in no_draft["annotations"][0]["result"] if r["from_name"] == "resolution_decision")["value"]["choices"] = ["use_native_draft"]
    with pytest.raises(ValueError, match="No native draft"):
        pilot.resolution_records(cfg, prepared["session"])


def test_export_requires_human_review_and_exact_resolution_binding(pilot_runtime):
    from androidcontrol_annotation.exporter import collect
    cfg, projects, cp, proposals = pilot_runtime
    prepared = pilot.prepare_draft_review(cfg, cp, proposals)
    submit_resolutions(projects, prepared)
    advanced = pilot.advance_pilot_review(cfg, prepared["session"])
    frozen = workflow.checkpoint(cfg)
    assert collect(cfg, frozen)[0] == []  # Prefills never constitute approval.
    task = projects[advanced["project_id"]][0]  # Original 4 has native + custom draft.
    result = copy.deepcopy(task["predictions"][0]["result"])
    next(r for r in result if r["from_name"] == "status")["value"]["choices"] = ["submitted"]
    result += [control("review_type", "self_review"), control("review_decision", "approved"),
               control("proposal_disposition", "modify"), control("proposal_response", "SYNTHETIC TEST ONLY: explicit fixture decision")]
    task["annotations"] = [{"id": 90001, "result": result, "completed_by": 7, "created_at": "2026-01-03T00:00:00Z", "updated_at": "2026-01-03T00:00:00Z", "last_action": "submitted"}]
    frozen = workflow.checkpoint(cfg)
    groups = collect(cfg, frozen)[0]
    assert len(groups) == 1 and groups[0]["review"]["review_type"] == "self_review"
    assert projects[1][0]["drafts"]  # Resolution proof preserves native drafts.
    task["data"]["comparison_html"] += "changed"
    with pytest.raises(IntegrityError, match="comparison/source data changed"):
        workflow.checkpoint(cfg)
