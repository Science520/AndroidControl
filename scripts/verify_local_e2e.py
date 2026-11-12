"""Opt-in API integration test. ONLY synthetic tasks, separate named TEST projects/runtime.

Run phase 1, restart Label Studio, then phase 2. Never annotates real research tasks.
"""
import argparse
import copy
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from conftest import annotation_result, synthetic_shard  # explicitly synthetic pytest fixtures
from androidcontrol_annotation.annotations import content_hash
from androidcontrol_annotation.exporter import export_approved
from androidcontrol_annotation.io import Config, read_json, read_jsonl, write_json
from androidcontrol_annotation.prepare import prepare, task_data
from androidcontrol_annotation.service import api, ensure_storage, form, rest, start, credentials
from androidcontrol_annotation.workflow import checkpoint, make_review_tasks


def run(phase):
    root = ROOT / "test-runtime/synthetic_e2e_verified"
    if phase == 1:
        if root.exists():
            raise ValueError("Test runtime exists; preserve it and use a new directory for another run")
        root.mkdir(parents=True)
        settings = yaml.safe_load((ROOT / "config.example.yaml").read_text())
        settings['label_studio_url'] = 'http://127.0.0.1:8082'
        settings['test_fixture_runtime'] = True
        (root / "config.yaml").write_text(yaml.safe_dump(settings))
        (root / "README.txt").write_text("SYNTHETIC TEST ONLY. No contents of this directory belong to the research dataset.\n")
        cfg = Config(root / "config.yaml")
        start(cfg, detach=True)
        (cfg.raw / "objects").mkdir()
        write_json(cfg.raw / "objects/splits.json", {"train": [123], "test": [456]})
        p = synthetic_shard(cfg.raw / "SYNTHETIC_TEST_ONLY.tfrecord")
        prepare(cfg, p, 1)
        client = api(cfg)
        project = client.projects.create(title="TEST ONLY · synthetic_demo · initial", label_config=form(), maximum_annotations=1)
        ensure_storage(cfg, project.id)
        candidate = read_jsonl(cfg.canonical / "candidates.jsonl")[0]
        gid = candidate["group_id"]
        obs = read_json(cfg.canonical / "observations" / (gid + ".json"))
        data = task_data(cfg, obs, candidate)
        task = client.tasks.create(project=project.id, data=data)
        state = cfg.state()
        state["initial"]["protocol_pilot"] = {"project_id": project.id, "tasks": {gid: task.id}}
        cfg.save_state(state)
        result = annotation_result.__wrapped__()
        ann = client.annotations.create(task.id, result=result, last_action="submitted")
        draft_result = copy.deepcopy(result)
        next(r for r in draft_result if r["from_name"] == "instruction_b1")["value"]["text"] = ["SYNTHETIC DRAFT: Open Bob's conversation."]
        draft = rest(cfg, "POST", f"/api/tasks/{task.id}/drafts", json={"result": draft_result, "lead_time": 1})
        cp = checkpoint(cfg)
        saved = read_json(cp / "ls_initial.json")[0]["tasks"][0]
        assert saved["drafts"] and saved["annotations"]
        write_json(root / "test_ids.json", {"task_id": task.id, "annotation_id": ann.id, "draft_id": draft["id"], "group_id": gid, "result": result})
        print(json.dumps({"synthetic_demo": True, "phase": 1, "project_id": project.id, "saved_annotation_and_draft": True, "checkpoint": str(cp)}))
        return
    cfg = Config(root / "config.yaml")
    ids = read_json(root / "test_ids.json")
    client = api(cfg)
    task = rest(cfg, "GET", f"/api/tasks/{ids['task_id']}/")
    assert task["drafts"] and task["annotations"]  # after actual service restart
    assert task["drafts"][0]["result"] != ids["result"]
    import requests, hashlib
    image = requests.get(cfg.url + task['data']['image'], headers={'Authorization': 'Token ' + credentials(cfg)['api_key']}, timeout=30)
    assert image.status_code == 200
    assert image.content.startswith(b'\x89PNG')
    rest(cfg, "DELETE", f"/api/drafts/{ids['draft_id']}/")
    cp1 = checkpoint(cfg)
    queue = make_review_tasks(cfg, cp1)
    assert queue["created"] == 1
    assert make_review_tasks(cfg, cp1)["created"] == 0
    review = next(iter(cfg.state()["reviews"].values()))
    review_task_id = review["tasks"][ids["group_id"]]["review_task_id"]
    prefilled = rest(cfg, "GET", f"/api/tasks/{review_task_id}/")
    assert not prefilled["annotations"] and prefilled["predictions"]
    result = ids["result"] + [{"from_name": "review_decision", "to_name": "screen", "type": "choices", "value": {"choices": ["approved"]}},
                              {"from_name": "review_type", "to_name": "screen", "type": "choices", "value": {"choices": ["self_review"]}}]
    # Synthetic approval verifies plumbing, never real data semantics.
    client.annotations.create(review_task_id, result=result, last_action="submitted")
    cp2 = checkpoint(cfg)
    exported = export_approved(cfg, cp2)
    assert exported["approved_groups"] == 1 and exported["examples"] == 4, exported
    for ex in read_jsonl(Path(exported["path"]) / "examples.jsonl"):
        assert set(ex["input"]) == {"raw_screenshot", "variant_instruction"}
        assert (Path(exported["path"]) / ex["input"]["raw_screenshot"]).exists()
    changed = copy.deepcopy(ids["result"])
    next(r for r in changed if r["from_name"] == "instruction_a1")["value"]["text"] = ["SYNTHETIC EDIT: Open Alice's conversation."]
    client.annotations.update(ids["annotation_id"], result=changed, last_action="updated")
    cp3 = checkpoint(cfg)
    stale = export_approved(cfg, cp3)
    assert stale["approved_groups"] == 0
    assert "review_source_revision_mismatch" in (Path(stale["path"]) / "review_queue.csv").read_text()
    report = {"synthetic_demo": True, "phase": 2, "restart_persistence": True, "review_prefill_not_approved": True,
              "local_files_route_returns_png": True,
              "review_import_idempotent": True, "four_member_export": True, "source_edit_invalidates_old_review": True,
              "snapshots": [str(cp1), str(cp2), str(cp3)], "positive_test_export": exported, "stale_test_export": stale}
    write_json(root / "verification.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", type=int, choices=[1, 2], required=True)
    run(parser.parse_args().phase)
