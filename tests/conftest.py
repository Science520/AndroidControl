"""All fixture contents are synthetic, constructed only in pytest temporary directories."""
import copy
import io
import json

import pytest
from PIL import Image

from androidcontrol_annotation.annotations import SEMANTIC_FLAGS
from androidcontrol_annotation.io import Config
from androidcontrol_annotation.sources import frame


@pytest.fixture
def annotation_result():
    result = []
    def control(name, key, value, kind=None):
        result.append({"from_name": name, "to_name": "screen", "type": kind or ("textarea" if key == "text" else "choices"), "value": {key: value}})
    for name, value in [("status", "submitted"), ("language", "en"), ("contrast_type", "object"), ("confidence", "high"), ("target_origin_a", "manual_visible_grounding"), ("target_origin_b", "manual_visible_grounding")]:
        control(name, "choices", [value])
    for slot, sentence in [("a1", "Open Alice's conversation."), ("a2", "Go to the chat with Alice."), ("b1", "Open Bob's conversation."), ("b2", "Go to the chat with Bob.")]:
        control("instruction_" + slot, "text", [sentence])
        control("origin_" + slot, "choices", ["human_counterfactual" if slot.startswith("b") else "human_paraphrase"])
    for name, value in [("evidence_a", "Visible Alice row."), ("evidence_b", "Visible Bob row."), ("decisive_difference", "Named conversation changes target.")]:
        control(name, "text", [value])
    control("semantics", "choices", SEMANTIC_FLAGS)
    for intent, y in [("A", 10), ("B", 50)]:
        for name, kind, value in [("target_boxes", "rectanglelabels", {"x": 10, "y": y, "width": 70, "height": 20, "rotation": 0, "rectanglelabels": [intent + "_target"]}),
                                   ("target_points", "keypointlabels", {"x": 40, "y": y + 10, "keypointlabels": [intent + "_click"]})]:
            result.append({"from_name": name, "to_name": "screen", "type": kind, "original_width": 400, "original_height": 800, "image_rotation": 0, "value": value})
    return result


@pytest.fixture
def runtime(tmp_path):
    import yaml
    c = {"data_root": "data", "state_root": "state", "checkpoints_root": "checkpoints", "exports_root": "exports", "backups_root": "backups", "label_studio_url": "http://127.0.0.1:18080", "download_budget_mib": 16, "candidate_seed": 7, "max_states_per_episode": 3, "pilot_size": 20, "target_groups": 100, "annotator_id": "synthetic_fixture"}
    p = tmp_path / "config.yaml"
    p.write_text(yaml.safe_dump(c))
    cfg = Config(p)
    (cfg.raw / "objects").mkdir()
    (cfg.raw / "objects/splits.json").write_text(json.dumps({"train": [123], "test": [456]}))
    (cfg.raw / "objects/test_subsplits.json").write_text(json.dumps({"IDD": [456], "task_unseen": [456]}))
    return cfg


def synthetic_shard(path, malformed=False, episode=123, same_images=False):
    from androidcontrol_annotation._vendor.tensorflow.core.example.example_pb2 import Example
    from androidcontrol_annotation._vendor.android_env.proto.a11y.android_accessibility_forest_pb2 import AndroidAccessibilityForest
    ex = Example()
    f = ex.features.feature
    f["episode_id"].int64_list.value.append(episode)
    f["goal"].bytes_list.value.append(b"SYNTHETIC TEST ONLY: open a conversation")
    for i in range(3):
        png = io.BytesIO()
        Image.new("RGB", (400, 800), "white" if same_images else (i * 50, 100, 200)).save(png, format="PNG")
        f["screenshots"].bytes_list.value.append(png.getvalue())
        f["screenshot_widths"].int64_list.value.append(400)
        f["screenshot_heights"].int64_list.value.append(800)
        forest = AndroidAccessibilityForest()
        window = forest.windows.add()
        for y, label in [(80, "Alice"), (400, "Bob")]:
            nd = window.tree.nodes.add(text=label, is_clickable=True, is_enabled=True, is_visible_to_user=True, package_name="synthetic.demo")
            nd.bounds_in_screen.left, nd.bounds_in_screen.top = 40, y
            nd.bounds_in_screen.right, nd.bounds_in_screen.bottom = 320, y + 160
        f["accessibility_trees"].bytes_list.value.append(forest.SerializeToString())
    for i in range(1 if malformed else 2):
        f["actions"].bytes_list.value.append(json.dumps({"action_type": "click", "x": 100, "y": 100, "unknown_synthetic_field": "preserve"}).encode())
        f["step_instructions"].bytes_list.value.append(b"Open the conversation.")
    path.write_bytes(frame(ex.SerializeToString()))
    return path
