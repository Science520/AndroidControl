"""Evaluator-only grounding metrics. No inference backend imports this module."""
from __future__ import annotations

import itertools
import json
import math
import random
import re
from collections import defaultdict

SLOTS = ("A1", "A2", "B1", "B2")
METRICS = ("target_hit_rate", "pair_joint_accuracy", "intent_switch_accuracy", "paraphrase_consistency", "invalid_action_rate")


def invalid(reason, state="invalid"):
    return {"state": state, "action": None, "x": None, "y": None, "reason": reason}


def normalize_action(value):
    if not isinstance(value, dict):
        return invalid("expected_json_object")
    if set(value) - {"state", "action", "x", "y", "reason"}:
        return invalid("unexpected_action_fields")
    state = value.get("state")
    if state in {"invalid", "abstain"}:
        if any(value.get(k) is not None for k in ("x", "y", "action")):
            return invalid("non_click_state_contains_action")
        return invalid(str(value.get("reason", state)), state)
    if state != "click" or value.get("action", "click") != "click":
        return invalid("expected_click_or_explicit_abstention")
    x, y = value.get("x"), value.get("y")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in (x, y)):
        return invalid("non_finite_or_non_numeric_coordinates")
    if not (0 <= x <= 1 and 0 <= y <= 1):
        return invalid("coordinates_out_of_unit_interval")
    return {"state": "click", "action": "click", "x": float(x), "y": float(y), "reason": None}


def parse_response(raw, adapter="json_unit"):
    """Never guess coordinate units, clamp, or extract one of several actions."""
    raw = raw.strip()
    if adapter == "json_unit":
        if raw.startswith("```json\n") and raw.endswith("\n```"):
            raw = raw[8:-4]
        def unique_keys(pairs):
            result = {}
            for k, v in pairs:
                if k in result:
                    raise ValueError("duplicate JSON key")
                result[k] = v
            return result
        try:
            return normalize_action(json.loads(raw, object_pairs_hook=unique_keys, parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x))))
        except (ValueError, TypeError):
            return invalid("malformed_json")
    if adapter == "uitars_1000":
        # Explicit alternative adapter for a declared native UI-TARS action
        # format. It accepts exactly one click and no reasoning/other actions.
        m = re.fullmatch(r"click\(start_box=['\"]\(\s*([0-9.]+)\s*,\s*([0-9.]+)\s*\)['\"]\)", raw)
        if not m:
            return invalid("unsupported_native_action_format")
        try:
            return normalize_action({"state": "click", "x": float(m[1])/1000, "y": float(m[2])/1000})
        except ValueError:
            return invalid("malformed_native_coordinate")
    raise ValueError("Unknown adapter: " + adapter)


def hit(action, box, width, height):
    if action["state"] != "click":
        return False
    # Half-open original-pixel boxes match the annotation validator. Unit 1.0
    # is a valid output coordinate but is outside a half-open image boundary.
    x, y = action["x"] * width, action["y"] * height
    x1, y1, x2, y2 = box
    return x1 <= x < x2 and y1 <= y < y2


def box_distance(action, box, width, height):
    if action["state"] != "click":
        return None
    x, y = action["x"]*width, action["y"]*height
    x1, y1, x2, y2 = box
    return math.hypot(max(x1-x, 0, x-x2), max(y1-y, 0, y-y2))


def _percentile(values, p):
    values = sorted(values)
    i = p*(len(values)-1)
    lo, hi = math.floor(i), math.ceil(i)
    return values[lo] + (values[hi]-values[lo])*(i-lo)


def bootstrap(rows, unit="episode_id", seed=20261113, replicates=2000):
    clusters = defaultdict(list)
    for row in rows:
        clusters[row[unit]].append(row)
    keys = sorted(clusters)
    if len(keys) < 2:
        return {"unit": unit, "clusters": len(keys), "replicates": 0, "seed": seed, "ci95": {k: None for k in METRICS},
                "limitation": "Fewer than two independent clusters; no informative bootstrap interval."}
    rng = random.Random(seed)
    samples = {k: [] for k in METRICS}
    for _ in range(replicates):
        selected = [r for key in rng.choices(keys, k=len(keys)) for r in clusters[key]]
        for metric in METRICS:
            samples[metric].append(sum(r[metric] for r in selected)/len(selected))
    return {"unit": unit, "clusters": len(keys), "replicates": replicates, "seed": seed,
            "ci95": {k: [_percentile(v, .025), _percentile(v, .975)] for k, v in samples.items()},
            "limitation": "Percentile cluster bootstrap is exploratory with few clusters; no significance claim."}


def evaluate(groups, predictions, bootstrap_unit="episode_id", seed=20261113, replicates=2000):
    expected = {(g["group_id"], s) for g in groups for s in SLOTS}
    index = {}
    for p in predictions:
        key = (p["group_id"], p["variant_id"])
        if key not in expected:
            raise ValueError("Prediction outside this approved dataset: " + str(key))
        if key in index:
            raise ValueError("Duplicate prediction: " + str(key))
        index[key] = p
    if expected - index.keys():
        raise ValueError("Incomplete inference run; missing outputs are run failures, not model abstentions")
    rows, errors = [], []
    for g in groups:
        actions, hits, membership, distances = {}, {}, {}, {}
        for slot in SLOTS:
            p = index.get((g["group_id"], slot))
            a = normalize_action(p["action"]) if p else invalid("missing_prediction")
            actions[slot] = a
            membership[slot] = next((i for i in ("A", "B") if hit(a, g["targets"][i]["box_xyxy"], g["width"], g["height"])), "outside" if a["state"] == "click" else a["state"])
            hits[slot] = membership[slot] == slot[0]
            distances[slot] = box_distance(a, g["targets"][slot[0]]["box_xyxy"], g["width"], g["height"])
            if not hits[slot]:
                invalid_action = a["state"] != "click"
                wrong_target = membership[slot] in {"A", "B"}
                near = distances[slot] is not None and distances[slot] <= .01*math.hypot(g["width"], g["height"])
                code = "Invalid action" if invalid_action else {"object": "Object confusion", "attribute": "Attribute confusion", "function": "Functional confusion", "spatial": "Spatial grounding error"}.get(g["contrast_type"], "Spatial grounding error") if wrong_target else "Spatial grounding error"
                errors.append({"group_id": g["group_id"], "variant_id": slot, "category": code,
                               "target_membership": membership[slot], "distance_to_intended_box_pixels": distances[slot],
                               "outside_both_targets": membership[slot] == "outside", "near_miss_candidate": near,
                               "interpretation": "invalid output" if invalid_action else "wrong annotated target; language versus localization cause unresolved" if wrong_target else "outside both boxes; target identification unknown",
                               "causal_attribution": "not_identifiable_from_click_alone", "manual_review_required": not invalid_action})
        same_location = any(actions[a]["state"] == actions[b]["state"] == "click" and math.hypot(actions[a]["x"]-actions[b]["x"], actions[a]["y"]-actions[b]["y"]) <= 1e-6 for a in ("A1", "A2") for b in ("B1", "B2"))
        unstable = [intent for intent in ("A", "B") if membership[intent+"1"] != membership[intent+"2"]]
        if same_location:
            errors.append({"group_id": g["group_id"], "variant_id": "cross_intent", "category": "Instruction insensitivity", "interpretation": "same A/B location within 1e-6 normalized distance; observational flag", "causal_attribution": "not_identifiable_from_click_alone", "manual_review_required": True})
        for intent in unstable:
            errors.append({"group_id": g["group_id"], "variant_id": intent+"1/"+intent+"2", "category": "Paraphrase instability", "interpretation": "different membership in annotated A/B regions or invalid/outside states; not proof of different UI controls", "causal_attribution": "not_identifiable_from_click_alone", "manual_review_required": True})
        rows.append({"group_id": g["group_id"], "episode_id": g["episode_id"], "contrast_type": g["contrast_type"],
                     **{s+"_hit": int(hits[s]) for s in SLOTS}, **{s+"_membership": membership[s] for s in SLOTS},
                     "target_hit_rate": sum(hits.values())/4, "pair_joint_accuracy": int(all(hits.values())),
                     "intent_switch_accuracy": sum(hits["A"+j] and hits["B"+j] for j in ("1", "2"))/2,
                     "paraphrase_consistency": sum(hits[i+"1"] and hits[i+"2"] for i in ("A", "B"))/2,
                     "invalid_action_rate": sum(a["state"] != "click" for a in actions.values())/4,
                     "abstention_rate": sum(a["state"] == "abstain" for a in actions.values())/4,
                     "same_cross_intent_location": same_location, "unstable_intents": ",".join(unstable)})
    contrast = defaultdict(list)
    for row in rows:
        contrast[row["contrast_type"]].append(row)
    summary = lambda rs: {k: sum(r[k] for r in rs)/len(rs) if rs else None for k in METRICS}
    metrics = {"status": "evaluated" if rows else "not_evaluated", "groups": len(rows), "instructions": len(rows)*4,
               "prediction_records": len(predictions), "missing_predictions": len(expected)-len(index), "aggregate": summary(rows),
               "per_contrast_type": {k: {"groups": len(rs), **summary(rs)} for k, rs in sorted(contrast.items())},
               "uncertainty": bootstrap(rows, bootstrap_unit, seed, replicates)}
    return metrics, rows, errors


def lexical_similarity(a, b):
    # Explicit lexical proxy, never called a semantic embedding score.
    x, y = (set(re.findall(r"\w+", s.casefold())) for s in (a, b))
    return len(x & y)/len(x | y) if x | y else 0.


def relational_features(groups, model_predictions):
    """Within-group exploratory relations; predictions/losses may be absent."""
    index = {(p["model_id"], p["group_id"], p["variant_id"]): p for p in model_predictions}
    models = sorted({p["model_id"] for p in model_predictions})
    out = []
    for g in groups:
        variants = {v["variant_id"]: v for v in g["variants"]}
        for s, t in itertools.combinations(SLOTS, 2):
            disagreements, accuracies = [], []
            for model in models:
                p, q = index.get((model, g["group_id"], s)), index.get((model, g["group_id"], t))
                if not p or not q:
                    continue
                a, b = normalize_action(p["action"]), normalize_action(q["action"])
                if a["state"] == b["state"] == "click":
                    disagreements.append(math.hypot(a["x"]-b["x"], a["y"]-b["y"]))
                accuracies.append([hit(a, g["targets"][s[0]]["box_xyxy"], g["width"], g["height"]), hit(b, g["targets"][t[0]]["box_xyxy"], g["width"], g["height"])])
            out.append({"group_id": g["group_id"], "sample_1": s, "sample_2": t, "same_screenshot": True,
                        "different_intended_targets": s[0] != t[0], "same_action_primitive": True,
                        "different_action_functions": (s[0] != t[0]) if g["contrast_type"] == "function" else None,
                        "lexical_jaccard": lexical_similarity(variants[s]["instruction"], variants[t]["instruction"]),
                        "semantic_embedding_cosine": None, "embedding_status": "not_computed_no_encoder",
                        "mean_prediction_distance": sum(disagreements)/len(disagreements) if disagreements else None,
                        "individual_hit_scores": [sum(x[i] for x in accuracies)/len(accuracies) for i in (0, 1)] if accuracies else None,
                        "pair_joint_hit": sum(all(x) for x in accuracies)/len(accuracies) if accuracies else None,
                        "per_sample_loss": None, "pair_preservation_training_benefit": None,
                        "limitation": "Exploratory association only; no marginal or causal relational utility estimate."})
    return out
