"""Phase 0 audit (CPU, read-only). Writes audit_phase0.json. Never opens the test split."""
import collections, hashlib, json, pathlib
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parent; ROOT = RR.parents[2]; L = RR / "lora"
sha = lambda p: hashlib.file_digest(open(p, "rb"), "sha256").hexdigest()
out = {"checkpoints": {}, "data": {}, "native_predictions": {}, "code": {}}
out["code"] = {"train_masked.py": sha(L / "train_masked.py"), "train_masked.seed1_frozen.py": sha(L / "train_masked.seed1_frozen.py"), "build_data.py": sha(L / "build_data.py")}
reg = json.loads((ROOT / "experiments/gui_factory/registry/encoders.json").read_text())["encoders"][0]
MODEL = ROOT / "experiments/remote_a100/runtime/models/qwen25_vl_3b" / reg["revision"]
out["base_model"] = {"revision": reg["revision"], "files_checked": len(reg["files"]), "all_hashes_match": all(sha(MODEL / f["path"]) == f["sha256"] for f in reg["files"])}
man = json.loads((L / "data/manifest.json").read_text()); out["data"]["manifest_sha256"] = sha(L / "data/manifest.json"); out["data"]["test_split_read"] = man["test_split_read"]
D = {}
for n in ("train_subset.jsonl", "eval_validation.jsonl", "eval_probe_labelled.jsonl"):
    D[n] = [json.loads(l) for l in (L / "data" / n).read_text().splitlines()]; out["data"][n] = {"rows": len(D[n]), "sha256_matches_manifest": sha(L / "data" / n) == man["files"][n]["sha256"], "splits": dict(collections.Counter(r["split"] for r in D[n])),
                                                                                                  "episodes": len({r["episode_id"] for r in D[n]}), "keys": sorted(D[n][0])}
tr, va, pr = D["train_subset.jsonl"], D["eval_validation.jsonl"], D["eval_probe_labelled.jsonl"]
ep = lambda x: {(r["split"], r["episode_id"]) for r in x}; epid = lambda x: {r["episode_id"] for r in x}
out["data"]["overlap"] = {"train_vs_validation_episode_ids": len(epid(tr) & epid(va)), "train_vs_probe_episode_ids": len(epid(tr) & epid(pr)), "probe_vs_validation_episode_ids": len(epid(pr) & epid(va)),
                          "train_vs_validation_screenshot_sha": len({r["screenshot_sha256"] for r in tr} & {r["screenshot_sha256"] for r in va}), "train_vs_validation_source_ids": len({r["source_id"] for r in tr} & {r["source_id"] for r in va}),
                          "train_vs_probe_screenshot_sha": len({r["screenshot_sha256"] for r in tr} & {r["screenshot_sha256"] for r in pr})}
# images: every validation / probe screenshot exists and its bytes hash to the recorded sha
bad = [r["source_id"] for r in va + pr if not (ROOT / r["screenshot"]).exists() or sha(ROOT / r["screenshot"]) != r["screenshot_sha256"]]
out["data"]["evaluation_images"] = {"checked": len(va) + len(pr), "missing_or_hash_mismatch": len(bad)}
# history causality: rebuild from the source records; history must equal the targets of the <=3 immediately preceding steps of the same episode
src = {}
for l in open(RR.parent / "v2/A/records.jsonl"):
    r = json.loads(l)
    if r["split"] in ("train", "validation"): src[r["source_id"]] = r
out["data"]["source_records_sha256_matches"] = sha(RR.parent / "v2/A/records.jsonl") == man["source_records_sha256"]
out["data"]["source_splits_loaded"] = sorted({r["split"] for r in src.values()})
byep = collections.defaultdict(list)
for r in src.values(): byep[(r["split"], r["episode_id"])].append(r)
for v in byep.values(): v.sort(key=lambda r: r["step_id"])
def tgt(r):
    a = r["action"]; t = a["action_type"]; w, h = r["screenshot"]["width"], r["screenshot"]["height"]
    if t in ("click", "long_press"): return {"action": t, "x": round(a["x"] / w, 4), "y": round(a["y"] / h, 4)}
    if t == "scroll": return {"action": "scroll", "direction": a["direction"]}
    if t == "input_text": return {"action": "type", "text": a["text"]}
    if t == "open_app": return {"action": "open_app", "app_name": a["app_name"]}
    return {"action": {"navigate_back": "back", "navigate_home": "home", "wait": "wait"}[t]}
hist_bad = tgt_bad = text_bad = future = cur_leak = 0; gaps = 0
for name, rows in (("validation", va), ("probe", pr)):
    for r in rows:
        s = src[r["source_id"]]; seq = byep[(s["split"], s["episode_id"])]; k = [x["source_id"] for x in seq].index(r["source_id"]); prev = seq[max(0, k - 3):k]
        hist_bad += r["history"] != [tgt(x) for x in prev]; future += any(x["step_id"] >= s["step_id"] for x in prev); tgt_bad += r["target"] != tgt(s)
        text_bad += r["goal"] != s["instruction"] or r["step_instruction"] != s["step_instruction"]
        gaps += [x["step_id"] for x in seq] != list(range(seq[0]["step_id"], seq[0]["step_id"] + len(seq)))  # per row; episodes with a missing step
out["data"]["history_and_targets"] = {"rows_checked": len(va) + len(pr), "history_not_equal_to_previous_3_targets": int(hist_bad), "history_containing_current_or_future_step": int(future), "target_mismatch_with_source": int(tgt_bad),
                                      "goal_or_step_instruction_mismatch_with_source": int(text_bad), "rows_in_episodes_with_non_contiguous_step_ids": int(gaps)}
# how often does the text itself reveal the answer (not a leak: it is the dataset's own instruction, but it bounds interpretation)
def reveals(r, text):
    t = r["target"]; text = text.casefold()
    if t["action"] == "type": return t["text"].strip().casefold() in text
    if t["action"] == "open_app": return t["app_name"].strip().casefold() in text
    return None
for nm, rows in (("validation", va),):
    o = {}
    for a in ("type", "open_app"):
        rs = [r for r in rows if r["target"]["action"] == a]
        o[a] = {"n": len(rs), "answer_string_in_step_instruction": sum(reveals(r, r["step_instruction"]) for r in rs), "answer_string_in_goal": sum(reveals(r, r["goal"]) for r in rs)}
    o["history_last_action_equals_target"] = sum(bool(r["history"]) and r["history"][-1] == r["target"] for r in rows)
    out["data"]["answer_string_availability_" + nm] = o
out["data"]["validation_action_counts"] = dict(collections.Counter(r["target"]["action"] for r in va)); out["data"]["validation_rows_with_history"] = sum(bool(r["history"]) for r in va)
out["data"]["validation_history_length"] = dict(collections.Counter(len(r["history"]) for r in va))
ids = {"validation": [r["source_id"] for r in va], "probe_labelled": [r["source_id"] for r in pr]}
for c in ("screen", "goal_history", "step"):
    for s in (20261125, 20261126, 20261127):
        d = L / "runs" / f"{c}_seed{s}"; cp = d / "checkpoint-02000"; m = json.loads((cp / "manifest.json").read_text()); conf = json.loads((d / "config.json").read_text()); res = json.loads((d / "result.json").read_text()); ac = json.loads((cp / "adapter_config.json").read_text())
        out["checkpoints"][f"{c}_seed{s}"] = {"path": str(cp.relative_to(RR)), "files": sorted(p.name for p in cp.iterdir()), "manifest_step": m["step"], "manifest_hashes_match": all(sha(cp / n) == h for n, h in m["files"].items()),
            "adapter_sha256": sha(cp / "adapter_model.safetensors"), "adapter_bytes": (cp / "adapter_model.safetensors").stat().st_size, "adapter_r_alpha_targets": [ac["r"], ac["lora_alpha"], sorted(ac["target_modules"])],
            "adapter_base_is_pinned_revision": ac["base_model_name_or_path"].endswith(reg["revision"]), "config_sha256": sha(d / "config.json"), "config_condition": conf["condition"], "config_seed": conf["seed"], "config_steps": conf["steps"],
            "max_pixels": conf["max_pixels"], "min_pixels": conf["min_pixels"], "model_revision": conf["model_revision"], "system_prompt_sha256": conf["system_prompt_sha256"], "data_manifest_sha256": conf["data_manifest_sha256"],
            "source_code_sha256": conf["source_code_sha256"], "schedule_sha256": conf["schedule_sha256"], "final_test_used": conf["final_test_used"], "result_completed": res["completed"], "optimizer_steps": res["optimizer_steps"], "test_evaluation": res["test_evaluation"]}
        o = {}
        for ev in ("validation", "probe_labelled"):
            p = [json.loads(l) for l in (d / f"predictions_{ev}.jsonl").read_text().splitlines()]
            o[ev] = {"rows": len(p), "sha256": sha(d / f"predictions_{ev}.jsonl"), "ids_match_data_order": [x["source_id"] for x in p] == ids[ev], "invalid_outputs": sum(not x["valid"] for x in p), "step_accuracy": round(100 * sum(x["step_correct"] for x in p) / len(p), 2)}
        out["native_predictions"][f"{c}_seed{s}"] = o
ck = out["checkpoints"]; uniq = lambda k: sorted({str(v[k]) for v in ck.values()})
out["checkpoint_summary"] = {"n": len(ck), "all_manifests_match": all(v["manifest_hashes_match"] for v in ck.values()), "distinct_adapter_hashes": len({v["adapter_sha256"] for v in ck.values()}), "model_revisions": uniq("model_revision"),
                             "system_prompt_hashes": uniq("system_prompt_sha256"), "data_manifest_hashes": uniq("data_manifest_sha256"), "source_code_hashes": uniq("source_code_sha256"), "max_pixels": uniq("max_pixels"), "all_completed_2000": all(v["optimizer_steps"] == 2000 and v["result_completed"] for v in ck.values()),
                             "any_test_use": any(v["final_test_used"] or v["test_evaluation"] for v in ck.values())}
(HERE / "audit_phase0.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ("code", "base_model", "data", "checkpoint_summary")}, indent=1)); print({k: (v["adapter_sha256"][:12], v["config_sha256"][:12], v["schedule_sha256"][:8], v["source_code_sha256"][:8]) for k, v in ck.items()})
print({k: {e: (x["ids_match_data_order"], x["invalid_outputs"], x["step_accuracy"]) for e, x in v.items()} for k, v in out["native_predictions"].items()})
