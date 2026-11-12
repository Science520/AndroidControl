from __future__ import annotations

import hashlib
import io
import json
import random
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote

from google.protobuf.json_format import MessageToDict
from PIL import Image

from . import __version__
from .io import IntegrityError, digest, file_hash, read_json, read_jsonl, write_bytes, write_json, write_jsonl
from .sources import decode, decode_text, iter_shard, normalize_action, split_info

PARSER_VERSION = "android_env:f1f51b4897e8a000bb352784e5350521666140db;protobuf-v1"
RULE_VERSION = "train-click-visible-nomination-episode-cap-app-roundrobin-v1"


def parse_tree(raw, episode, observation):
    from ._vendor.android_env.proto.a11y.android_accessibility_forest_pb2 import AndroidAccessibilityForest
    result = {"parser_version": PARSER_VERSION, "status": "empty" if not raw else "parsed", "windows": [], "nodes": []}
    try:
        forest = AndroidAccessibilityForest.FromString(raw)
        if not forest.windows:
            result["status"] = "empty"
        for wi, window in enumerate(forest.windows):
            wd = MessageToDict(window, preserving_proto_field_name=True, always_print_fields_with_no_presence=True)
            wd.pop("tree", None)
            result["windows"].append(wd)
            for ni, node in enumerate(window.tree.nodes):
                nd = MessageToDict(node, preserving_proto_field_name=True, always_print_fields_with_no_presence=True)
                nd["node_ref"] = {"episode_id": episode, "observation": observation, "window": wi, "node": ni, "window_id": window.id, "node_id": node.unique_id}
                result["nodes"].append(nd)
    except Exception as exc:
        result.update(status="parse_failed", error=type(exc).__name__ + ": " + str(exc), windows=[], nodes=[])
    return result


def visible_nominations(tree, width, height):
    nodes = []
    for node in tree["nodes"]:
        b = node.get("bounds_in_screen", {})
        coords = [b.get(k, 0) for k in ["left", "top", "right", "bottom"]]
        x1, y1, x2, y2 = coords
        if (node.get("is_clickable") and node.get("is_enabled") and node.get("is_visible_to_user")
                and (node.get("text") or node.get("content_description")) and 0 <= x1 < x2 <= width and 0 <= y1 < y2 <= height):
            nodes.append({"node_ref": node["node_ref"], "text": node.get("text"), "content_description": node.get("content_description"), "bbox": coords})
    return nodes


def source_meta(path):
    path = Path(path).resolve()
    meta = read_json(path.with_name(path.name + ".source.json"))
    sha = file_hash(path)
    if meta:
        if meta.get("sha256") != sha:
            raise IntegrityError(f"Local source checksum mismatch: {path}")
        return meta
    return {"source_uri": path.as_uri(), "sha256": sha, "full_object_verified": False, "mode": "local_file", "upstream_checksum_status": "unavailable"}


def prepare(cfg, path, limit):
    path = Path(path).resolve()
    old = cfg.sources()
    if old.get("manifest_id"):
        cfg.verify_manifest(old)
    meta = source_meta(path)
    # Keep an immutable local source copy even when a caller supplies an external file.
    if not path.is_relative_to(cfg.data_root):
        local = cfg.raw / "local" / (meta["sha256"] + ".tfrecord")
        local.parent.mkdir(parents=True, exist_ok=True)
        if local.exists():
            if file_hash(local) != meta["sha256"]:
                raise IntegrityError("Existing local source copy has changed")
        else:
            shutil.copyfile(path, local)
        path = local
    if meta.get("prefix_path"):
        p = cfg.data_root / meta["prefix_path"]
        if file_hash(p) != meta["prefix_sha256"]:
            raise IntegrityError("Original stream prefix has changed")
    memberships, split_raw = split_info(cfg)
    episode_manifests = {e["manifest_id"]: e for e in old["episodes"]}
    artifacts = {a["path"]: a for a in old.get("artifacts", [])}
    registered_raw = [path, cfg.raw / "objects/splits.json", cfg.raw / "objects/test_subsplits.json"]
    if meta.get("prefix_path"):
        registered_raw.append(cfg.data_root / meta["prefix_path"])
    sidecar = path.with_name(path.name + ".source.json")
    if sidecar.exists():
        registered_raw.append(sidecar)
    for raw_path in registered_raw:
        if raw_path.exists():
            artifacts[str(raw_path.relative_to(cfg.data_root))] = {"path": str(raw_path.relative_to(cfg.data_root)), "sha256": file_hash(raw_path)}
    objects = {digest(o): o for o in old["objects"]}
    objects[digest(meta)] = meta
    counts = Counter()

    def artifact(rel, content):
        existing = cfg.data_root / rel
        # Protobuf map iteration order can differ across processes. Preserve exact existing
        # JSON bytes when decoded values are identical, never rewrite them just for ordering.
        if rel.endswith(".json") and existing.exists() and json.loads(existing.read_bytes()) == json.loads(content):
            content = existing.read_bytes()
        write_bytes(cfg.data_root / rel, content, immutable=True)
        artifacts[rel] = {"path": rel, "sha256": hashlib.sha256(content).hexdigest()}

    for record_index, payload in enumerate(iter_shard(path, limit)):
        record_index += meta.get("record_start_index", 0)
        record_sha = hashlib.sha256(payload).hexdigest()
        locator = {"source_shard": meta["source_uri"], "source_record_index": record_index}
        eid = None
        try:
            f, types = decode(payload)
            required = ["episode_id", "goal", "screenshots", "accessibility_trees", "screenshot_widths", "screenshot_heights", "actions", "step_instructions"]
            if any(k not in f for k in required):
                raise ValueError("Missing features: " + str([k for k in required if k not in f]))
            if len(f["episode_id"]) != 1 or len(f["goal"]) != 1:
                raise ValueError("episode_id and goal must have exactly one value")
            eid = decode_text(f["episode_id"][0])
            n = len(f["screenshots"])
            if n < 2 or any(len(f[k]) != n for k in ["accessibility_trees", "screenshot_widths", "screenshot_heights"]) or any(len(f[k]) != n - 1 for k in ["actions", "step_instructions"]):
                raise ValueError("N screenshots/trees/dimensions must align with N-1 actions/instructions")
            images, actions = [], []
            for i, png in enumerate(f["screenshots"]):
                with Image.open(io.BytesIO(png)) as im:
                    if im.format != "PNG":
                        raise ValueError("Screenshot is not PNG")
                    width, height = im.size
                    im.verify()
                if (width, height) != (f["screenshot_widths"][i], f["screenshot_heights"][i]):
                    raise ValueError(f"PNG size disagrees with source at observation {i}")
                images.append({"image_sha256": hashlib.sha256(png).hexdigest(), "width": width, "height": height})
                if i < n - 1:
                    raw_action = json.loads(decode_text(f["actions"][i]))
                    actions.append(normalize_action(raw_action, width, height))
            # Validate the entire episode before exposing any normal observations.
            instructions = [decode_text(v) for v in f["step_instructions"]]
            goal = decode_text(f["goal"][0])
            episode_key = digest({**locator, "episode_id": eid})[:24]
            ep = {**locator, "episode_id": eid, "record_sha256": record_sha, "images": images,
                  "source_memberships": sorted(memberships.get(eid, [])), "split_files": split_raw,
                  "features": {k: {"type": types[k], "length": len(v)} for k, v in f.items()},
                  "raw_record_path": f"canonical/records/{record_sha}.example", "importer_version": __version__}
            ep["manifest_id"] = digest(ep)
            episode_manifests[ep["manifest_id"]] = ep
            existing_ep = read_json(cfg.canonical / "episodes" / (episode_key + ".json"))
            if existing_ep and existing_ep != ep:
                raise IntegrityError("Same episode locator resolves to changed content or split metadata")
            artifact(ep["raw_record_path"], payload)
            artifact(f"canonical/episodes/{episode_key}.json", json.dumps(ep, ensure_ascii=False, indent=2).encode() + b"\n")
            for i, image in enumerate(images):
                image_rel = f"media/images/{image['image_sha256']}.png"
                artifact(image_rel, f["screenshots"][i])
                tree_rel = f"canonical/trees/{episode_key}-{i}.pb"
                artifact(tree_rel, f["accessibility_trees"][i])
                tree = parse_tree(f["accessibility_trees"][i], eid, i)
                tree_json_rel = tree_rel + ".json"
                artifact(tree_json_rel, json.dumps(tree, ensure_ascii=False, indent=2).encode() + b"\n")
                packages = {nd.get("package_name") for nd in tree["nodes"] if nd.get("package_name") and nd.get("is_visible_to_user")}
                # Multiple windows/packages are not treated as a reliably identified foreground app.
                app = next(iter(packages)) if len(packages) == 1 else "unknown"
                source = {"dataset": "AndroidControl", **locator, "episode_id": eid, "step_index": i,
                          "source_checksum": {"record_sha256": record_sha, "upstream_object": meta.get("object"), "full_object_verified": meta["full_object_verified"]},
                          "source_memberships": ep["source_memberships"], "source_split_raw": split_raw,
                          "image_relpath": image_rel, **image, "app_or_package": app,
                          "app_identity_provenance": "derived_accessibility_single_visible_package" if app != "unknown" else "unknown",
                          "source_manifest_id": ep["manifest_id"], "importer_version": __version__}
                group_id = "ac-" + digest({**locator, "episode_id": eid, "observation": i})[:24]
                obs = {"group_id": group_id, "source": source, "is_final_observation": i == n - 1,
                       "source_reference": {"goal_original": goal, "step_instruction_original": instructions[i] if i < n - 1 else None,
                                            "action_original": actions[i]["raw"] if i < n - 1 else None,
                                            "accessibility_reference": {"raw_path": tree_rel, "parsed_path": tree_json_rel, "status": tree["status"], "parser_version": PARSER_VERSION},
                                            "context_reference": {"policy": "reference_only", "episode_manifest": f"canonical/episodes/{episode_key}.json", "observation_index": i}},
                       "normalized_action": actions[i] if i < n - 1 else None,
                       "nominations": visible_nominations(tree, image["width"], image["height"])}
                if meta.get("synthetic_demo"):
                    obs["synthetic_demo"] = True
                existing_obs = read_json(cfg.canonical / "observations" / (group_id + ".json"))
                if existing_obs:
                    # Additional object-level verification may be acquired later (e.g. full
                    # download after prefix). Keep the first immutable group's checksum claim;
                    # the new object evidence is recorded in the aggregate manifest instead.
                    previous = existing_obs["source"]["source_checksum"]
                    if previous["record_sha256"] != record_sha:
                        raise IntegrityError("Same observation locator changed source record bytes")
                    obs["source"]["source_checksum"] = previous
                artifact(f"canonical/observations/{group_id}.json", json.dumps(obs, ensure_ascii=False, indent=2).encode() + b"\n")
            counts["episodes_ok"] += 1
            counts["observations"] += n
        except IntegrityError:
            raise
        except Exception as exc:
            qkey = digest(locator)[:24]
            write_bytes(cfg.data_root / f"quarantine/{qkey}.example", payload, immutable=True)
            write_json(cfg.data_root / f"quarantine/{qkey}.json", {**locator, "episode_id": eid, "record_sha256": record_sha, "reason": str(exc)}, immutable=True)
            counts["quarantined"] += 1
    manifest = {"manifest_version": "1.0.0", "importer_version": __version__, "episodes": sorted(episode_manifests.values(), key=lambda e: e["manifest_id"]),
                "objects": sorted(objects.values(), key=digest), "split_files": split_raw, "artifacts": sorted(artifacts.values(), key=lambda a: a["path"]),
                "coverage_note": "Duplicate/leakage checks cover imported observations only, not unread episodes or the full upstream corpus."}
    manifest["manifest_id"] = digest(manifest)
    write_json(cfg.canonical / "manifests" / (manifest["manifest_id"] + ".json"), manifest, immutable=True)
    write_json(cfg.canonical / "source_manifest.json", manifest)
    queues = build_queues(cfg)
    return {**counts, **queues, "manifest_id": manifest["manifest_id"]}


def observations(cfg):
    return [read_json(p) for p in sorted((cfg.canonical / "observations").glob("*.json"))]


def build_queues(cfg):
    obs = observations(cfg)
    images = defaultdict(list)
    for o in obs:
        images[o["source"]["image_sha256"]].append(o)
    conflicts = set()
    for sha, records in images.items():
        member = {m for o in records for m in o["source"]["source_memberships"]}
        if "splits.json:train" in member and "splits.json:test" in member:
            conflicts.add(sha)
    old = {c["group_id"]: c for c in read_jsonl(cfg.canonical / "candidates.jsonl")}
    rng = random.Random(cfg.values["candidate_seed"])
    shuffled = sorted(obs, key=lambda x: x["group_id"])
    rng.shuffle(shuffled)
    shuffled.sort(key=lambda o: len(o["nominations"]) < 2)
    buckets = defaultdict(list)
    for o in shuffled:
        buckets[o["source"]["app_or_package"]].append(o)
    ordered = []
    while any(buckets.values()):
        for key in sorted(buckets):
            if buckets[key]:
                ordered.append(buckets[key].pop(0))
    per_episode = Counter(c["episode_id"] for c in old.values())
    result = list(old.values())
    for o in ordered:
        s = o["source"]
        if o["group_id"] in old:
            continue
        if o.get("synthetic_demo") or o["is_final_observation"] or o["normalized_action"]["action_type"] != "click" or "splits.json:train" not in s["source_memberships"]:
            continue
        if s["image_sha256"] in conflicts or per_episode[s["episode_id"]] >= cfg.values["max_states_per_episode"]:
            continue
        queue = "protocol_pilot" if sum(c["queue"] == "protocol_pilot" for c in result) < cfg.values["pilot_size"] else "main_annotation"
        result.append({"group_id": o["group_id"], "episode_id": s["episode_id"], "queue": queue,
                       "protocol_pilot": queue == "protocol_pilot", "candidate_sampling_seed": cfg.values["candidate_seed"],
                       "sampling_rule_version": RULE_VERSION, "source_family_id": None, "family_provenance": "unavailable",
                       "duplicate_cluster_id": "sha256-" + s["image_sha256"], "nomination_count": len(o["nominations"])})
        per_episode[s["episode_id"]] += 1
    for c in result:
        o = next(x for x in obs if x["group_id"] == c["group_id"])
        c["exact_train_test_conflict"] = o["source"]["image_sha256"] in conflicts
    write_jsonl(cfg.canonical / "candidates.jsonl", result)
    index = [{"group_id": o["group_id"], "episode_id": o["source"]["episode_id"], "image_sha256": o["source"]["image_sha256"],
              "source_memberships": o["source"]["source_memberships"], "duplicate_cluster_id": "sha256-" + o["source"]["image_sha256"],
              "source_family_id": None, "family_provenance": "unavailable", "exact_train_test_conflict": o["source"]["image_sha256"] in conflicts,
              "duplicate_count": len(images[o["source"]["image_sha256"]]), "is_final_observation": o["is_final_observation"],
              "queue_reason": "final_no_action" if o["is_final_observation"] else ("unknown_split" if not o["source"]["source_memberships"] else ("click" if o["normalized_action"]["action_type"] == "click" else "source_action_not_in_core"))} for o in obs]
    write_jsonl(cfg.canonical / "split_grouping_manifest.jsonl", index)
    tasks = [task_data(cfg, read_json(cfg.canonical / "observations" / (c["group_id"] + ".json")), c) for c in result if not c["exact_train_test_conflict"]]
    write_json(cfg.canonical / "ls_tasks.json", [{"data": t} for t in tasks])
    return {"candidates": len(tasks), "pilot": sum(c["protocol_pilot"] for c in result), "conflict_images": len(conflicts), "unknown_split_observations": sum(not o["source"]["source_memberships"] for o in obs)}


def task_data(cfg, obs, candidate):
    s, ref = obs["source"], obs["source_reference"]
    tree = read_json(cfg.data_root / ref["accessibility_reference"]["parsed_path"])
    return {"group_id": obs["group_id"], "source_binding_hash": digest(obs),
            "image": "/data/local-files/?d=" + quote(s["image_relpath"].removeprefix("media/"), safe="/"),
            "source_summary": f"episode {s['episode_id']} / step {s['step_index']} · {s['width']}×{s['height']} · {', '.join(s['source_memberships']) or 'unknown'} · {candidate['queue']}",
            "goal_original": ref["goal_original"], "step_instruction_original": ref["step_instruction_original"],
            "action_original_display": json.dumps(ref["action_original"], ensure_ascii=False),
            "tree_display": json.dumps({"status": tree["status"], "nominations_only_not_answers": obs["nominations"]}, ensure_ascii=False, indent=2),
            "source_locator": json.dumps({k: s[k] for k in ["source_shard", "source_record_index", "episode_id", "step_index", "image_sha256"]}, ensure_ascii=False),
            "reference_notice": "仅供来源核查。模型输入只有当前原图＋当前一条指令。不得依赖隐藏历史；B 分支未经执行。",
            "review_reference": "初标任务；尚未复核。"}
