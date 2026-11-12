import copy
import json

import pytest

from androidcontrol_annotation.annotations import check_content, content_hash, examples, select_annotation, target
from androidcontrol_annotation.io import IntegrityError, digest, file_hash, read_json, read_jsonl
from androidcontrol_annotation.prepare import observations, prepare, task_data
from androidcontrol_annotation.sources import iter_shard, normalize_action
from androidcontrol_annotation.workflow import revision
from conftest import synthetic_shard


def test_alignment_protobuf_and_idempotency(runtime):
    path = synthetic_shard(runtime.raw / "synthetic.tfrecord")
    first = prepare(runtime, path, 1)
    second = prepare(runtime, path, 1)
    assert first == second
    obs = observations(runtime)
    assert len(obs) == 3
    final = next(o for o in obs if o["is_final_observation"])
    assert final["normalized_action"] is None
    assert final["source_reference"]["step_instruction_original"] is None
    active = [o for o in obs if not o["is_final_observation"]]
    assert len(active) == 2  # repeated text is not deduplicated
    assert active[0]["source_reference"]["action_original"]["unknown_synthetic_field"] == "preserve"
    tree = read_json(runtime.data_root / active[0]["source_reference"]["accessibility_reference"]["parsed_path"])
    assert tree["status"] == "parsed" and tree["nodes"][0]["is_clickable"]
    assert len(active[0]["nominations"]) == 2
    assert runtime.verify_manifest()
    (runtime.data_root / active[0]["source"]["image_relpath"]).write_bytes(b"tampered")
    with pytest.raises(IntegrityError, match="hash mismatch"):
        prepare(runtime, path, 1)


def test_quarantine_and_record_crc(runtime):
    p = synthetic_shard(runtime.raw / "bad.tfrecord", malformed=True)
    assert prepare(runtime, p, 1)["quarantined"] == 1
    assert not observations(runtime)
    p.write_bytes(p.read_bytes()[:-1] + b"X")
    with pytest.raises(IntegrityError, match="checksum"):
        list(iter_shard(p, 1))


@pytest.mark.parametrize("size", [(400, 800), (1600, 900)])
def test_percent_pixel_geometry(annotation_result, size):
    w, h = size
    for row in annotation_result:
        if "original_width" in row:
            row.update(original_width=w, original_height=h)
    a = target(annotation_result, "A", {"width": w, "height": h})
    assert a["bbox_xyxy_pixels"] == [0.1*w, 0.1*h, 0.8*w, 0.3*h]
    assert a["representative_xy_pixels"] == [0.4*w, 0.2*h]
    point = next(r for r in annotation_result if r["from_name"] == "target_points")
    point["value"]["x"] = 100
    with pytest.raises(ValueError, match="outside percent bounds"):
        target(annotation_result, "A", {"width": w, "height": h})
    assert point["value"]["x"] == 100
    box = next(r for r in annotation_result if r["from_name"] == "target_boxes")
    box["value"].update(x=90, y=90, width=10, height=10)
    point["value"].update(x=99.999, y=99.999)
    edge = target(annotation_result, "A", {"width": w, "height": h})
    assert edge["representative_xy_pixels"][0] < w
    assert edge["representative_xy_pixels"][1] < h


def test_ambiguous_geometry_rejected(annotation_result):
    a = next(r for r in annotation_result if r["from_name"] == "target_boxes")
    annotation_result.append(copy.deepcopy(a))
    with pytest.raises(ValueError, match="exactly one"):
        target(annotation_result, "A", {"width": 400, "height": 800})
    annotation_result.pop()
    a["original_width"] = 600
    with pytest.raises(ValueError, match="disagree"):
        target(annotation_result, "A", {"width": 400, "height": 800})


def test_four_slots_input_whitelist_and_source_origins(runtime, annotation_result):
    p = synthetic_shard(runtime.raw / "synthetic.tfrecord")
    prepare(runtime, p, 1)
    candidate = read_jsonl(runtime.canonical / "candidates.jsonl")[0]
    obs = read_json(runtime.canonical / "observations" / (candidate["group_id"] + ".json"))
    # This is a structural unit fixture only; no approved artifact is written.
    group = check_content(obs, candidate, annotation_result)
    group["revision"] = 1
    ex = list(examples(group))
    assert [e["variant_id"] for e in ex] == ["A1", "A2", "B1", "B2"]
    assert all(set(e["input"]) == {"raw_screenshot", "variant_instruction"} for e in ex)
    assert len({e["input"]["raw_screenshot"] for e in ex}) == 1
    broken = [r for r in annotation_result if r["from_name"] != "instruction_b2"]
    with pytest.raises(ValueError, match="instruction_b2"):
        check_content(obs, candidate, broken)
    obs["synthetic_demo"] = True
    with pytest.raises(ValueError, match="synthetic_demo_excluded"):
        check_content(obs, candidate, annotation_result)


def test_selection_cancellation_draft_and_revision_binding(runtime, annotation_result):
    original = {"id": 1, "updated_at": "2026-11-08T00:00:00Z", "result": annotation_result}
    cancelled = {"id": 2, "updated_at": "2026-11-08T00:01:00Z", "was_cancelled": True}
    with pytest.raises(ValueError, match="cancelled"):
        select_annotation({"annotations": [original, cancelled]})
    with pytest.raises(ValueError, match="draft"):
        select_annotation({"annotations": [original], "drafts": [{"id": 3}]})
    imported = {**original, "last_action": "imported"}
    with pytest.raises(ValueError, match="not_human"):
        select_annotation({"annotations": [imported]})
    h1 = content_hash(annotation_result, "same-image-binding")
    r1 = revision(runtime, "synthetic-test", h1)
    assert revision(runtime, "synthetic-test", h1) == r1
    changed = copy.deepcopy(annotation_result)
    next(r for r in changed if r["from_name"] == "instruction_a1")["value"]["text"] = ["A changed human instruction."]
    h2 = content_hash(changed, "same-image-binding")
    assert h2 != h1 and revision(runtime, "synthetic-test", h2) > r1


def test_exact_train_test_conflict_isolated(runtime):
    p1 = synthetic_shard(runtime.raw / "train.tfrecord", same_images=True)
    prepare(runtime, p1, 1)
    assert read_jsonl(runtime.canonical / "candidates.jsonl")
    p2 = synthetic_shard(runtime.raw / "test.tfrecord", episode=456, same_images=True)
    prepare(runtime, p2, 1)
    assert all(c["exact_train_test_conflict"] for c in read_jsonl(runtime.canonical / "candidates.jsonl"))
    assert read_json(runtime.canonical / "ls_tasks.json") == []
    assert any("test_subsplits.json:IDD" in o["source"]["source_memberships"] and "test_subsplits.json:task_unseen" in o["source"]["source_memberships"] for o in observations(runtime))


def test_wait_and_input_text_keep_source_semantics():
    assert normalize_action({"action_type": "wait"}, 400, 800)["raw"] == {"action_type": "wait"}
    value = normalize_action({"action_type": "input_text", "text": "abc", "unknown": 7}, 400, 800)
    assert value["raw"]["unknown"] == 7 and value["action_type"] == "input_text"


def test_source_verification_upgrade_preserves_groups(runtime):
    from androidcontrol_annotation.io import write_json
    p = synthetic_shard(runtime.raw / "synthetic.tfrecord")
    sidecar = p.with_name(p.name + ".source.json")
    meta = {"source_uri": "gs://test-fixture/SYNTHETIC_ONLY", "sha256": file_hash(p), "full_object_verified": False}
    write_json(sidecar, meta)
    prepare(runtime, p, 1)
    before = observations(runtime)
    # The source sidecar is part of the old manifest: never overwrite it. Use another
    # local source object carrying additional verification of the same record bytes.
    p2 = runtime.raw / "full-synthetic.tfrecord"
    p2.write_bytes(p.read_bytes())
    write_json(p2.with_name(p2.name + ".source.json"), {**meta, "full_object_verified": True})
    prepare(runtime, p2, 1)
    assert observations(runtime) == before
    assert len(runtime.sources()["objects"]) == 2


def test_explicit_synthetic_source_never_becomes_candidate(runtime):
    from androidcontrol_annotation.io import write_json
    p = synthetic_shard(runtime.raw / "demo.tfrecord")
    write_json(p.with_name(p.name + ".source.json"), {"source_uri": "synthetic_demo", "sha256": file_hash(p), "full_object_verified": False, "synthetic_demo": True})
    prepare(runtime, p, 1)
    assert not read_jsonl(runtime.canonical / "candidates.jsonl")
    assert all(o["synthetic_demo"] for o in observations(runtime))
