from __future__ import annotations

import math
from collections import defaultdict

from . import SCHEMA_VERSION
from .io import IntegrityError, digest
from .models import Group

SEMANTIC_FLAGS = ["a_paraphrases_equivalent", "b_paraphrases_equivalent", "action_sets_distinct", "screen_sufficient", "targets_checked"]
NON_CONTENT = {"status", "review_decision", "review_type", "resolution_decision", "resolution_confirmed", "proposal_disposition", "proposal_response", "source_version_decision", "rejection_override", "rejection_evidence"}


def content_hash(result, binding):
    content = [{k: r[k] for k in ["from_name", "to_name", "type", "value", "original_width", "original_height", "image_rotation"] if k in r}
               for r in result if r.get("from_name") not in NON_CONTENT and not r.get("from_name", "").startswith("reference_")]
    return digest({"source_binding_hash": binding, "results": sorted(content, key=digest)})


def fields(result):
    grouped = defaultdict(list)
    for r in result:
        grouped[r.get("from_name")].append(r)
    return grouped


def one_value(result, name, key, required=True):
    rows = fields(result)[name]
    if not rows and not required:
        return ""
    if len(rows) != 1 or len(rows[0].get("value", {}).get(key, [])) != 1:
        raise ValueError(f"{name}: expected exactly one {key} value, found {len(rows)} controls")
    value = rows[0]["value"][key][0]
    if not isinstance(value, str) or (required and not value.strip()):
        raise ValueError(f"{name}: empty or invalid string")
    return value.strip()


def choice(result, name, required=True):
    return one_value(result, name, "choices", required)


def text(result, name, required=True):
    return one_value(result, name, "text", required)


def multi(result, name):
    rows = fields(result)[name]
    if not rows:
        return []
    if len(rows) != 1 or not isinstance(rows[0].get("value", {}).get("choices"), list):
        raise ValueError(f"{name}: multiple or invalid choices controls")
    values = rows[0]["value"]["choices"]
    if any(not isinstance(x, str) for x in values) or len(values) != len(set(values)):
        raise ValueError(f"{name}: invalid/duplicate choices")
    return values


def select_annotation(task):
    # A saved draft is pending human work, even if there is an older submitted annotation.
    if task.get("drafts"):
        raise ValueError("saved_draft_present")
    annotations = task.get("annotations", [])
    if not annotations:
        raise ValueError("unannotated")
    # Select newest revision by server timestamp then numeric ID, including skips/cancellations.
    # A new cancellation must never resurrect an older approved-looking annotation.
    latest = max(annotations, key=lambda a: (a.get("updated_at") or a.get("created_at") or "", a["id"]))
    if latest.get("was_cancelled") or latest.get("skipped"):
        raise ValueError("cancelled_or_skipped")
    if latest.get("last_action") == "imported":
        raise ValueError("prefill_not_human_submitted")
    return latest


def target(result, intent, source):
    boxes, points = [], []
    for r in result:
        if r.get("from_name") not in ["target_boxes", "target_points"]:
            continue
        v = r.get("value", {})
        expected_type = "rectanglelabels" if r["from_name"] == "target_boxes" else "keypointlabels"
        labels = v.get(expected_type, [])
        allowed = [["A_target"], ["B_target"]] if expected_type == "rectanglelabels" else [["A_click"], ["B_click"]]
        if r.get("type") != expected_type or r.get("to_name") != "screen" or labels not in allowed:
            raise ValueError("Unexpected/ambiguous geometry control or label")
        if labels == [intent + "_target"]:
            boxes.append(r)
        if labels == [intent + "_click"]:
            points.append(r)
    if len(boxes) != 1 or len(points) != 1:
        raise ValueError(f"{intent}: exactly one target box and one click required; got {len(boxes)} boxes, {len(points)} points")
    w, h = source["width"], source["height"]
    for r in boxes + points:
        if r.get("original_width") != w or r.get("original_height") != h:
            raise ValueError("LS original_width/height disagree with source PNG")
        if r.get("image_rotation", 0) != 0 or r["value"].get("rotation", 0) != 0:
            raise ValueError("Rotation is not supported")
    b, p = boxes[0]["value"], points[0]["value"]
    vals = [b.get(k) for k in ["x", "y", "width", "height"]] + [p.get("x"), p.get("y")]
    if any(type(v) not in [int, float] or not math.isfinite(v) for v in vals):
        raise ValueError("Non-finite or invalid geometry")
    x, y, bw, bh, px, py = vals
    if not (0 <= x < x + bw <= 100 and 0 <= y < y + bh <= 100 and 0 <= px < 100 and 0 <= py < 100):
        raise ValueError("Geometry outside percent bounds; no clamping performed")
    if not (x <= px < x + bw and y <= py < y + bh):
        raise ValueError("Representative point outside corresponding box")
    return {"action_type": "click", "target_id": intent + "_target", "bbox_xyxy_pixels": [x / 100 * w, y / 100 * h, (x + bw) / 100 * w, (y + bh) / 100 * h],
            "representative_xy_pixels": [px / 100 * w, py / 100 * h], "node_ref": None,
            "evidence_note": text(result, "evidence_" + intent.lower()), "target_origin": choice(result, "target_origin_" + intent.lower()),
            "verification_level": "manual_visible_unexecuted"}


def check_content(obs, candidate, result, language="en"):
    source = obs["source"]
    if source["dataset"] != "AndroidControl" or obs.get("synthetic_demo"):
        raise ValueError("synthetic_demo_excluded")
    if obs["is_final_observation"] or obs["normalized_action"]["action_type"] != "click":
        raise ValueError("source_action_not_core_click")
    if "splits.json:train" not in source["source_memberships"] or "splits.json:test" in source["source_memberships"] or candidate.get("exact_train_test_conflict"):
        raise ValueError("split_or_exact_duplicate_conflict")
    status = choice(result, "status")
    if status != "submitted":
        raise ValueError("initial_status_" + status)
    if choice(result, "language") != language or language not in ["en", "zh"]:
        raise ValueError("language_excluded_from_this_export")
    semantic = set(multi(result, "semantics"))
    if semantic != set(SEMANTIC_FLAGS):
        raise ValueError("all_five_human_semantic_checks_required")
    unresolved = set(multi(result, "reason_codes")) - {"source_correction", "other"}
    if unresolved:
        raise ValueError("unresolved_reason_codes:" + ",".join(sorted(unresolved)))
    a, b = target(result, "A", source), target(result, "B", source)
    box_a, box_b = a["bbox_xyxy_pixels"], b["bbox_xyxy_pixels"]
    if min(box_a[2], box_b[2]) > max(box_a[0], box_b[0]) and min(box_a[3], box_b[3]) > max(box_a[1], box_b[1]):
        raise ValueError("overlapping_targets_require_review")
    if b["target_origin"] != "manual_visible_grounding":
        raise ValueError("B_must_be_manual_visible_unexecuted")
    if a["target_origin"] == "source_action_observed":
        raw = obs["normalized_action"]
        x1, y1, x2, y2 = box_a
        if not (x1 <= raw["x"] < x2 and y1 <= raw["y"] < y2):
            raise ValueError("A_source_click_outside_target_record_source_correction")
        a["verification_level"] = "source_action_observed_human_target_checked"
    variants = []
    for slot in ["A1", "A2", "B1", "B2"]:
        origin = choice(result, "origin_" + slot.lower())
        instruction = text(result, "instruction_" + slot.lower())
        if origin == "source_exact" and instruction != obs["source_reference"]["step_instruction_original"]:
            raise ValueError(f"{slot}: source_exact differs from original step instruction")
        variants.append({"variant_id": slot, "intent_id": slot[0], "action_set_id": slot[0], "instruction": instruction,
                         "language": language, "text_origin": origin, "source_text_reference": "step_instruction_original" if origin in ["source_exact", "human_paraphrase", "source_correction"] else None,
                         "image_sha256": source["image_sha256"]})
    if any(variants[i]["instruction"] == variants[j]["instruction"] for i in [0, 1] for j in [2, 3]):
        raise ValueError("identical_instruction_across_opposing_intents")
    if variants[0]["instruction"] == variants[1]["instruction"] or variants[2]["instruction"] == variants[3]["instruction"]:
        raise ValueError("paraphrase_slots_must_have_different_wording")
    semantics = {"contrast_type": choice(result, "contrast_type"), "decisive_difference": text(result, "decisive_difference"), **{k: k in semantic for k in SEMANTIC_FLAGS}}
    # Validate additional required metadata through the same strict schema during export.
    choice(result, "confidence")
    return {"schema_version": SCHEMA_VERSION, "group_id": obs["group_id"], "source": source,
            "observation_spec": {"scope": "screen_local_next_action", "model_visible": ["raw_screenshot", "variant_instruction"], "history_policy": "none"},
            "source_reference": obs["source_reference"], "action_sets": {"A": [a], "B": [b]}, "variants": variants,
            "semantics": semantics, "lineage": {k: candidate[k] for k in ["source_family_id", "family_provenance", "duplicate_cluster_id", "protocol_pilot", "candidate_sampling_seed", "sampling_rule_version"]}}


def validate_group(group):
    Group.model_validate(group)
    if [v["variant_id"] for v in group["variants"]] != ["A1", "A2", "B1", "B2"]:
        raise ValueError("Exactly four unique, ordered variant slots required")
    for v in group["variants"]:
        if v["intent_id"] != v["variant_id"][0] or v["action_set_id"] != v["intent_id"] or v["image_sha256"] != group["source"]["image_sha256"]:
            raise ValueError("Variant image/intent/action-set binding mismatch")
    if group["observation_spec"]["model_visible"] != ["raw_screenshot", "variant_instruction"]:
        raise ValueError("Unexpected model-visible fields")
    for intent in ["A", "B"]:
        action = group["action_sets"][intent][0]
        if action["target_id"] != intent + "_target":
            raise ValueError("Target identity mismatch")
        x1, y1, x2, y2 = action["bbox_xyxy_pixels"]
        x, y = action["representative_xy_pixels"]
        if not (0 <= x1 < x2 <= group["source"]["width"] and 0 <= y1 < y2 <= group["source"]["height"] and x1 <= x < x2 and y1 <= y < y2):
            raise ValueError("Invalid pixel geometry")
    a, b = (group["action_sets"][k][0] for k in ["A", "B"])
    ba, bb = a["bbox_xyxy_pixels"], b["bbox_xyxy_pixels"]
    if min(ba[2], bb[2]) > max(ba[0], bb[0]) and min(ba[3], bb[3]) > max(ba[1], bb[1]):
        raise ValueError("Overlapping core targets require review")
    if b["target_origin"] != "manual_visible_grounding" or b["verification_level"] != "manual_visible_unexecuted":
        raise ValueError("B is manual visible grounding, unexecuted")
    if len({v["language"] for v in group["variants"]}) != 1:
        raise ValueError("Do not mix instruction languages in a group")
    if "splits.json:train" not in group["source"]["source_memberships"] or "splits.json:test" in group["source"]["source_memberships"]:
        raise ValueError("Only official train is eligible for core export")
    if not all(group["semantics"][flag] for flag in SEMANTIC_FLAGS):
        raise ValueError("Missing semantic check")
    if group["review"]["review_type"] == "independently_reviewed" and group["review"]["annotator_id"] == group["review"]["reviewer_id"]:
        raise ValueError("Same annotator/reviewer must be self_review")
    if group["review"]["review_type"] == "self_review" and group["review"]["annotator_id"] != group["review"]["reviewer_id"]:
        raise ValueError("Different reviewer must use independently_reviewed")
    return group


def examples(group):
    for variant in group["variants"]:
        yield {"schema_version": SCHEMA_VERSION, "group_id": group["group_id"], "revision": group["revision"], "variant_id": variant["variant_id"],
               "input": {"raw_screenshot": group["source"]["image_relpath"], "variant_instruction": variant["instruction"]},
               "target": {"accepted_actions": group["action_sets"][variant["action_set_id"]]},
               "metadata": {"image_sha256": group["source"]["image_sha256"], "language": variant["language"], "protocol_pilot": group["lineage"]["protocol_pilot"]}}
