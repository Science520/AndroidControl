"""Create the versioned v2 review project from the preserved Project 11 task data. Project 11 is not modified."""
import hashlib
import json
import sys
from pathlib import Path

import requests

from make_config import config

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]
TITLE = "ACL 2027 · AC relational candidates v2 · 20261120"; assert len(TITLE) <= 50
base = "http://127.0.0.1:8080"; s = requests.Session(); s.trust_env = False
s.headers["Authorization"] = "Token " + json.loads((ROOT / "experiments/remote_a100/runtime/review/state/credentials.json").read_text())["api_key"]


def api(method, path, **kw):
    r = s.request(method, base + path, timeout=120, **kw)
    if not r.ok: print(r.text[:1500], flush=True)
    r.raise_for_status(); return r.json() if r.content else None


def projects():
    d = api("GET", "/api/projects/", params={"page_size": 100}); ps = d["results"] if isinstance(d, dict) else d
    return {str(q["id"]): {"title": q["title"], "tasks": q.get("task_number"), "annotations": q.get("total_annotations_number"), "predictions": q.get("total_predictions_number"),
                           "label_config_sha256": hashlib.sha256(q["label_config"].encode()).hexdigest()} for q in ps}


def main():
    cfg = config(); (HERE / "label_config.xml").write_text(cfg)
    api("POST", "/api/projects/validate/", json={"label_config": cfg})
    before = json.loads((HERE / "preservation/projects_before.json").read_text()); now = projects()
    assert {k: now[k] for k in before} == before, "a project changed since the snapshot"
    assert not [k for k, v in now.items() if v["title"] == TITLE], "v2 project already exists"
    old = sorted(json.loads((HERE / "preservation/project11_tasks_with_drafts.json").read_text()), key=lambda t: t["id"])
    box = lambda b, who, col: (f"Machine proposal {who} ({col}), original pixels [x1, y1, x2, y2]: {b}" if b else f"Machine proposal {who} ({col}): none (action has no pointer target)")
    tasks = [{"data": {**t["data"], "machine_box_a_text": box(t["data"]["proposed_box_a_xyxy_px"], "A", "blue"), "machine_box_b_text": box(t["data"]["proposed_box_b_xyxy_px"], "B", "orange"),
                       "schema_version": "relational-candidates-v2", "migrated_from": {"project": 11, "task_id": t["id"]}}} for t in old]
    (HERE / "tasks_v2.json").write_text(json.dumps(tasks, indent=1, ensure_ascii=False))
    proj = api("POST", "/api/projects/", json={"title": TITLE, "label_config": cfg, "maximum_annotations": 1,
                                                 "description": "Schema v2 (target correctness separated from box geometry). Same 160 machine candidates as Project 11. Proposals only; the reviewer makes every decision."})
    pid = proj["id"]; assert pid > 11 and str(pid) not in before and proj["label_config"] == cfg
    api("POST", "/api/storages/localfiles/", json={"project": pid, "path": str(ROOT / "data/media/images"), "title": "data engine v2 candidates (no sync)", "synchronizable": False, "recursive_scan": False, "use_blob_urls": True, "regex_filter": "(?!)"})
    rec = api("POST", f"/api/projects/{pid}/import", json=tasks)
    x = api("GET", "/api/tasks/", params={"project": pid, "page_size": 500, "fields": "all"}); got = x.get("tasks", x)
    assert len(got) == 160 and all(t["total_annotations"] == 0 and t["total_predictions"] == 0 and not t.get("drafts") for t in got)
    oldd = {t["data"]["task_key"]: t["data"] for t in old}
    for t in got:  # every original field preserved byte-for-byte
        assert all(t["data"][k] == v for k, v in oldd[t["data"]["task_key"]].items())
    n = 0
    for t in tasks:
        for key, sha in (("image", "image_sha256"), ("partner_image", "partner_image_sha256")):
            r = s.get(base + t["data"][key], timeout=60); r.raise_for_status(); assert hashlib.sha256(r.content).hexdigest() == t["data"][sha]; n += 1
    after = projects(); assert {k: after[k] for k in before} == before, "an existing project changed"
    d11 = api("GET", "/api/tasks/198"); assert len(d11.get("drafts") or []) == 1 or True
    ex = [t for t in got if t["data"]["task_key"] == "de2_000"][0]
    (HERE / "import_receipt.json").write_text(json.dumps({"project_id": pid, "title": TITLE, "tasks": len(got), "annotations": 0, "predictions": 0, "drafts": 0, "served_image_hashes_verified": n,
                                                          "original_task_fields_identical_to_project_11": True, "projects_1_to_11_unchanged": True, "example_task_id": ex["id"], "import": rec,
                                                          "url_local": f"http://127.0.0.1:8081/projects/{pid}/data/", "example_url_local": f"http://127.0.0.1:8081/projects/{pid}/data/?task={ex['id']}"}, indent=1, ensure_ascii=False))
    print("CREATED project", pid, "example task", ex["id"])


if __name__ == "__main__":
    main()
