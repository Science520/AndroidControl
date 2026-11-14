"""Synthetic read-only audit integration: submitted never means approved."""
import copy
from types import SimpleNamespace

import yaml

from androidcontrol_annotation.io import Config, write_json, write_jsonl

import dataset
from common import sha256, verify_seal


def test_no_implicit_approval_and_source_files_unchanged(tmp_path, monkeypatch):
    config = tmp_path/"config.yaml"
    config.write_text(yaml.safe_dump({"data_root": "source_data", "state_root": "source_state", "checkpoints_root": "source_checkpoints",
                                    "exports_root": "source_exports", "backups_root": "source_backups", "label_studio_url": "http://127.0.0.1:18080",
                                    "download_budget_mib": 16, "candidate_seed": 7, "max_states_per_episode": 3, "pilot_size": 20,
                                    "target_groups": 100, "annotator_id": "SYNTHETIC_TEST_ONLY"}))
    cfg = Config(config)
    gid = "synthetic-never-approved"
    task = {"id": 4, "data": {"group_id": gid, "source_binding_hash": "synthetic-binding"}, "drafts": [],
            "annotations": [{"id": 6, "updated_at": "2026-01-01T00:00:00Z", "completed_by": 1,
                             "result": [{"from_name": "status", "to_name": "screen", "type": "choices", "value": {"choices": ["submitted"]}}]}]}
    original = copy.deepcopy(task)
    cfg.save_state({"initial": {"protocol_pilot": {"project_id": 1, "tasks": {gid: 4}}}, "reviews": {}})
    write_jsonl(cfg.canonical/"candidates.jsonl", [{"group_id": gid}])
    write_json(cfg.canonical/"observations"/(gid+".json"), {"source": {"episode_id": "synthetic-e", "step_index": 0, "image_sha256": "not-an-image"}})
    cp = cfg.checkpoints_root/"synthetic-checkpoint"
    cp.mkdir()
    meta = {"checkpoint_id": "synthetic-not-real", "created_at": "2026-01-01T00:00:00Z"}
    write_json(cp/"checkpoint_manifest.json", meta)
    write_json(cp/"ls_initial.json", [{"tasks": [task]}])
    write_json(cp/"ls_reviews.json", [])
    monkeypatch.setattr(cfg, "verify_manifest", lambda: {})
    monkeypatch.setattr(dataset, "api", lambda c: SimpleNamespace(projects=SimpleNamespace(list=lambda: [SimpleNamespace(id=1,title="SYNTHETIC TEST ONLY")])) )
    monkeypatch.setattr(dataset, "native_tasks", lambda c, p: [copy.deepcopy(task)])
    monkeypatch.setattr(dataset, "load_checkpoint", lambda c, p: (cp, meta))
    monkeypatch.setattr(dataset, "check_content", lambda *args, **kwargs: {})  # structural validity is not approval
    def collector(context, path):
        assert context.state_root != cfg.state_root
        return [], [{"group_id": gid, "reason": "not_reviewed"}], {"counts": {"approved": 0}}, cp, meta
    monkeypatch.setattr(dataset, "collect", collector)
    before = {str(p): sha256(p) for root in (cfg.data_root, cfg.state_root, cfg.checkpoints_root) for p in root.rglob("*") if p.is_file()}
    out = tmp_path/"experiment-output"
    out.mkdir()
    groups, summary = dataset.audit_and_prepare(cfg, out)
    assert groups == [] and summary["approved_self_review_groups"] == 0
    assert summary["source_status_counts"] == {"submitted": 1}
    assert summary["excluded_groups"] == 1 and summary["label_studio_writes"] == 0
    assert (out/"dataset/model_inputs.jsonl").read_text() == ""
    assert "no_frozen_human_self_review_submission" in (out/"audit/exclusions.jsonl").read_text()
    assert all(sha256(path) == value for path,value in before.items())
    assert task == original
    verify_seal(out/"dataset")
    verify_seal(out/"audit")
