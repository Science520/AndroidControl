"""Synthetic fixtures only; these predictions are never experiment results."""
import copy
import json

import pytest
from PIL import Image

from common import dump, object_hash, seal, sha256, verify_seal
from learning import learning_plan, sample_strategies, split_groups
from protocol import METRICS, evaluate, hit, normalize_action, parse_response, relational_features
from runtime import build_prompt, infer, load_inputs


def group(gid="synthetic-only-g1", episode="synthetic-e1", image="synthetic-image-1"):
    return {"group_id": gid, "episode_id": episode, "step_index": 0, "image_sha256": image,
            "width": 100, "height": 100, "contrast_type": "object",
            "targets": {"A": {"box_xyxy": [0, 0, 40, 100]}, "B": {"box_xyxy": [60, 0, 100, 100]}},
            "variants": [{"variant_id": s, "intent_id": s[0], "instruction": "SYNTHETIC TEST ONLY: " + s} for s in ("A1", "A2", "B1", "B2")]}


def predictions(g):
    return [{"model_id": "synthetic_fixture_not_a_model", "group_id": g["group_id"], "variant_id": s,
             "action": {"state": "click", "x": .2 if s[0] == "A" else .8, "y": .5}} for s in ("A1", "A2", "B1", "B2")]


@pytest.mark.parametrize("raw,reason", [
    ('{"state":"click","x":true,"y":0.2}', "non_finite_or_non_numeric_coordinates"),
    ('{"state":"click","x":NaN,"y":0.2}', "malformed_json"),
    ('{"state":"click","x":1.1,"y":0.2}', "coordinates_out_of_unit_interval"),
    ('{"state":"click","x":"20","y":0.2}', "non_finite_or_non_numeric_coordinates"),
    ('{"x":20,"y":20}', "expected_click_or_explicit_abstention"),
    ('click(20,20)', "malformed_json"),
    ('{"state":"abstain","x":0.3}', "non_click_state_contains_action"),
    ('{"state":"click","x":0.2,"x":0.8,"y":0.2}', "malformed_json"),
    ('{"state":"click","x":0.2,"y":0.2,"target_box":[1,2,3,4]}', "unexpected_action_fields"),
])
def test_invalid_output_is_not_guessed_or_clamped(raw, reason):
    result = parse_response(raw)
    assert result["state"] == "invalid" and result["reason"] == reason
    assert result["x"] is None and result["y"] is None


def test_explicit_coordinate_contract_and_edges():
    a = parse_response('```json\n{"state":"click","x":0,"y":1}\n```')
    assert a["state"] == "click" and a["y"] == 1
    assert not hit(a, [0, 0, 100, 100], 100, 100)  # half-open edge
    assert parse_response("click(start_box='(200,500)')", "uitars_1000")["x"] == .2
    assert parse_response("click(start_box='(2000,500)')", "uitars_1000")["state"] == "invalid"
    assert parse_response("Thought: click(start_box='(200,500)')", "uitars_1000")["state"] == "invalid"


def test_hand_calculated_metrics_and_episode_bootstrap():
    a, b = group(), group("synthetic-g2", "synthetic-e1", "synthetic-image-2")
    p = predictions(a) + predictions(b)
    p[5]["action"]["x"] = .8  # A2 hits B
    p[6]["action"] = {"state": "abstain", "reason": "synthetic test"}
    p[7]["action"] = {"state": "invalid", "reason": "synthetic test"}
    m, rows, errors = evaluate([a, b], p, replicates=100)
    assert m["aggregate"] == {"target_hit_rate": .625, "pair_joint_accuracy": .5, "intent_switch_accuracy": .5,
                               "paraphrase_consistency": .5, "invalid_action_rate": .25}
    assert m["uncertainty"]["clusters"] == 1  # not eight instructions
    assert all(v is None for v in m["uncertainty"]["ci95"].values())
    assert len(rows) == 2
    assert {e["category"] for e in errors} >= {"Object confusion", "Invalid action", "Paraphrase instability"}


def test_same_cross_intent_location_is_observational_insensitivity():
    g = group()
    p = predictions(g)
    p[2]["action"]["x"] = .2
    _, rows, errors = evaluate([g], p)
    assert rows[0]["same_cross_intent_location"]
    assert any(e["category"] == "Instruction insensitivity" for e in errors)


def test_bootstrap_reproducible_without_variant_independence():
    a, b = group(), group("synthetic-g2", "synthetic-e2", "synthetic-image-2")
    p = predictions(a) + predictions(b)
    p[4]["action"]["x"] = .5
    one = evaluate([a, b], p, seed=31, replicates=100)[0]
    two = evaluate([a, b], p, seed=31, replicates=100)[0]
    assert one == two and one["uncertainty"]["clusters"] == 2
    assert one["per_contrast_type"]["object"]["groups"] == 2


def test_empty_is_not_zero_and_incomplete_is_run_failure():
    assert all(v is None for v in evaluate([], [])[0]["aggregate"].values())
    g = group()
    with pytest.raises(ValueError, match="Incomplete inference"):
        evaluate([g], predictions(g)[:1])
    with pytest.raises(ValueError, match="Duplicate"):
        evaluate([g], predictions(g) + predictions(g)[:1])
    extra = predictions(g)
    extra[0]["group_id"] = "unapproved-extra"
    with pytest.raises(ValueError, match="outside this approved dataset"):
        evaluate([g], extra)


def test_single_click_cannot_prove_correct_object_identification():
    g = group()
    p = predictions(g)
    p[0]["action"]["x"] = .401
    _, _, errors = evaluate([g], p)
    error = next(e for e in errors if e["variant_id"] == "A1")
    assert error["near_miss_candidate"]
    assert error["outside_both_targets"]
    assert error["causal_attribution"] == "not_identifiable_from_click_alone"


def test_episode_duplicate_components_never_cross_splits():
    gs = [group("g"+str(i), "e"+str(i), "image"+str(i)) for i in range(12)]
    gs[1]["episode_id"] = gs[0]["episode_id"]
    gs[2]["image_sha256"] = gs[1]["image_sha256"]
    split = split_groups(gs)
    assignment = {gid: name for name in ("train", "validation", "test") for gid in split[name]}
    assert assignment["g0"] == assignment["g1"] == assignment["g2"]
    assert len(assignment) == len(gs)
    assert split == split_groups(gs)
    assert split_groups(gs[:3])["status"] == "no_valid_three_way_holdout"


def test_sampling_checks_do_not_hide_exposure_confound():
    gs = [group("g"+str(i), "e"+str(i), "img"+str(i)) for i in range(10)]
    plan = sample_strategies(gs, 16, 13)
    assert all(len(v) == len(set(v)) == 16 for v in plan["arms"].values())
    assert not plan["screenshot_exposure_matched"]
    assert plan["active_training_token_budget_matched"] is None
    assert not plan["training_authorized_by_this_plan"]
    assert not learning_plan(gs, False)["training_executed"]


def test_missing_embeddings_losses_and_benefits_stay_missing():
    features = relational_features([group()], [])
    assert len(features) == 6
    assert sum(f["different_intended_targets"] for f in features) == 4
    assert all(f["semantic_embedding_cosine"] is None and f["pair_preservation_training_benefit"] is None for f in features)


def test_input_isolation_and_screenshot_checksum(tmp_path):
    image = tmp_path / "synthetic.png"
    Image.new("RGB", (100, 100), "white").save(image)
    image = image.rename(tmp_path / (sha256(image)+".png"))
    row = {"example_id": "synthetic:g:A1", "input": {"raw_screenshot": image.name, "current_instruction": "SYNTHETIC TEST ONLY: open the item"}}
    path = tmp_path/"inputs.jsonl"
    path.write_text(json.dumps(row)+"\n")
    assert load_inputs(path, tmp_path) == [row]
    prompt = build_prompt(row["input"]["current_instruction"])
    assert "SYNTHETIC TEST ONLY" in prompt
    assert "synthetic:g:A1" not in prompt
    row["input"]["target_box"] = [1, 2, 3, 4]
    path.write_text(json.dumps(row)+"\n")
    with pytest.raises(ValueError, match="Unexpected model input"):
        load_inputs(path, tmp_path)
    del row["input"]["target_box"]
    row["input"]["raw_screenshot"] = "../outside.png"
    path.write_text(json.dumps(row)+"\n")
    with pytest.raises(ValueError, match="inside the dataset"):
        load_inputs(path, tmp_path)


def test_zero_approved_inputs_never_load_a_model(tmp_path, monkeypatch):
    import runtime
    def fail(*args):
        raise AssertionError("Inference initialization must not run")
    monkeypatch.setattr(runtime, "TransformersLocal", fail)
    path = tmp_path/"inputs.jsonl"
    path.write_text("")
    p, status = infer({"id": "not_a_real_model"}, {"available": True}, path, tmp_path, parse_response)
    assert p == [] and status["status"] == "blocked_no_approved_data" and not status["model_loaded"]


def test_append_only_artifacts_detect_tampering(tmp_path):
    dump(tmp_path/"data.json", {"synthetic": True})
    with pytest.raises(FileExistsError):
        dump(tmp_path/"data.json", {"overwrite": True})
    manifest = seal(tmp_path)
    assert verify_seal(tmp_path) == manifest
    (tmp_path/"data.json").write_text("changed")
    with pytest.raises(ValueError, match="artifact changed"):
        verify_seal(tmp_path)


def test_nested_manifest_is_covered_by_outer_seal(tmp_path):
    nested = tmp_path/"nested"
    dump(nested/"data.json", {"synthetic": True})
    seal(nested)
    manifest = seal(tmp_path)
    assert "nested/artifact_manifest.json" in manifest["files"]
    (nested/"artifact_manifest.json").write_text("changed")
    with pytest.raises(ValueError, match="artifact changed"):
        verify_seal(tmp_path)
