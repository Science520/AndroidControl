"""Aggregate the masked-input LoRA runs (CPU). Reads runs/*/result.json and predictions; writes masked_input_summary.json."""
import collections, json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; CONDS = ["screen", "goal_history", "step"]


def boot(v, eps, n=2000, seed=0):
    v = np.asarray(v, float); u, inv = np.unique(eps, return_inverse=True); s = np.bincount(inv, v, len(u)); c = np.bincount(inv, minlength=len(u))
    b = np.random.default_rng(seed).integers(0, len(u), (n, len(u))); m = s[b].sum(1) / c[b].sum(1)
    return [round(100 * float(v.mean()), 1), round(100 * float(np.quantile(m, .025)), 1), round(100 * float(np.quantile(m, .975)), 1)]


runs = {}
for d in sorted((HERE / "runs").iterdir()):
    if d.name.startswith("smoke") or not (d / "result.json").exists(): continue
    r = json.loads((d / "result.json").read_text()); r["pred"] = {k: [json.loads(l) for l in (d / f"predictions_{k}.jsonl").read_text().splitlines()] for k in ("validation", "probe_labelled")}; runs[d.name] = r
out = {"runs": {}, "paired": {}, "by_probe_cell": {}, "probe_agreement": {}}
for name, r in runs.items():
    row = {k: r.get(k) for k in ("condition", "mode", "seed", "optimizer_steps", "image_exposures", "nonpadding_tokens", "supervised_tokens", "training_loss_first_50_mean", "training_loss_last_50_mean", "final_validation_loss", "train_seconds", "total_seconds")}
    row["initial_validation_loss"] = r["validation_loss_curve"][0]["validation_loss"] if r["validation_loss_curve"] else None; row["peak_gpu_memory_gib"] = round(r["peak_gpu_memory_bytes"] / 2**30, 2)
    for ev in ("validation", "probe_labelled"):
        m = r["metrics"][ev]; p = r["pred"][ev]; eps = [x["episode_id"] for x in p]
        row[ev] = {"n": m["n"], "episodes": m["episodes"], "step_accuracy": boot([x["step_correct"] for x in p], eps), "action_type_accuracy": boot([x["type_correct"] for x in p], eps),
                   "balanced_accuracy": round(100 * m["balanced_accuracy"], 1), "macro_f1": round(100 * m["macro_f1"], 1), "strict_validity": round(100 * m["strict_validity"], 1),
                   "coordinate_error_mean": m["coordinate_error_mean_when_both_pointer"], "coordinate_error_median": m["coordinate_error_median"], "pointer_pairs": m["pointer_pairs"],
                   "episode_macro_step_accuracy": round(100 * m["episode_macro_step_accuracy"], 1), "generation_seconds_per_example": round(m["generation_seconds"] / m["n"], 2),
                   "per_action": {t: {"support": v["support"], "predicted": v["predicted"], "recall": None if v["recall"] is None else round(100 * v["recall"], 1), "step_accuracy": None if v["step_accuracy"] is None else round(100 * v["step_accuracy"], 1)} for t, v in m["per_action"].items()},
                   "predicted_type_distribution": dict(collections.Counter(x.get("pred_type", "INVALID") for x in p))}
    out["runs"][name] = row
groups = collections.defaultdict(dict)
for name, r in runs.items(): groups[(r["mode"], r["seed"])][r["condition"]] = r
for (mode, seed), g in groups.items():
    for ev in ("validation", "probe_labelled"):
        for a, b in (("goal_history", "screen"), ("step", "screen"), ("step", "goal_history")):
            if a in g and b in g:
                pa, pb = g[a]["pred"][ev], g[b]["pred"][ev]; assert [x["source_id"] for x in pa] == [x["source_id"] for x in pb]
                out["paired"][f"{mode}/seed{seed}/{ev}/{a}-minus-{b}"] = {"step": boot(np.array([x["step_correct"] for x in pa], float) - np.array([x["step_correct"] for x in pb], float), [x["episode_id"] for x in pa]),
                                                                           "type": boot(np.array([x["type_correct"] for x in pa], float) - np.array([x["type_correct"] for x in pb], float), [x["episode_id"] for x in pa])}
    cells = ["screen_alone", "needs_goal", "needs_history_given_goal", "needs_step_instruction", "unresolved_by_probe"]
    for c in CONDS:
        if c in g:
            p = g[c]["pred"]["probe_labelled"]
            out["by_probe_cell"][f"{mode}/seed{seed}/{c}"] = {k: {"n": sum(x["probe_cell"] == k for x in p), "step": round(100 * float(np.mean([x["step_correct"] for x in p if x["probe_cell"] == k])), 1), "type": round(100 * float(np.mean([x["type_correct"] for x in p if x["probe_cell"] == k])), 1)} for k in cells}
    if "screen" in g:  # does the instruction-blind VLM do better on steps the probe called screen-sufficient?
        p = g["screen"]["pred"]["probe_labelled"]; a = np.array([x["step_correct"] for x in p if x["probe_cell"] == "screen_alone"], float); b = np.array([x["step_correct"] for x in p if x["probe_cell"] != "screen_alone"], float)
        rng = np.random.default_rng(0); d = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(4000)]
        out["probe_agreement"][f"{mode}/seed{seed}/screen-only VLM: screen_alone minus other cells"] = [round(100 * float(a.mean() - b.mean()), 1), round(100 * float(np.quantile(d, .025)), 1), round(100 * float(np.quantile(d, .975)), 1)]
    if "step" in g and "screen" in g:
        ps, pl = g["screen"]["pred"]["probe_labelled"], g["step"]["pred"]["probe_labelled"]
        out["probe_agreement"][f"{mode}/seed{seed}/VLM instruction gain (step right, screen wrong) by cell"] = {k: round(100 * float(np.mean([y["step_correct"] and not x["step_correct"] for x, y in zip(ps, pl) if x["probe_cell"] == k])), 1) for k in cells}
# across seeds (mode "run" only): mean / sd / per-seed values, and per-seed paired differences
ms = collections.defaultdict(lambda: collections.defaultdict(list)); CONDS4 = CONDS + ["goal"]
for name, r in sorted(runs.items()):
    if r["mode"] != "run": continue
    for ev in ("validation", "probe_labelled"):
        m = r["metrics"][ev]
        for k in ("step_accuracy", "action_type_accuracy", "balanced_accuracy", "macro_f1", "strict_validity"): ms[(r["condition"], ev, k)][r["seed"]] = 100 * m[k]
        ms[(r["condition"], ev, "coordinate_error_median")][r["seed"]] = m["coordinate_error_median"]
    ms[(r["condition"], "train", "final_validation_loss")][r["seed"]] = r["final_validation_loss"]; ms[(r["condition"], "train", "train_seconds")][r["seed"]] = r["train_seconds"]
out["across_seeds"] = {f"{c}/{ev}/{k}": {"seeds": sorted(v), "values": [round(v[s], 3) for s in sorted(v)], "mean": round(float(np.mean(list(v.values()))), 2), "sd": round(float(np.std(list(v.values()), ddof=1)), 2) if len(v) > 1 else None} for (c, ev, k), v in ms.items()}
out["paired_across_seeds"] = {}
for ev in ("validation", "probe_labelled"):
    for a, b in (("goal_history", "screen"), ("step", "screen"), ("step", "goal_history"), ("goal", "screen"), ("goal_history", "goal")):
        common = sorted(set(ms[(a, ev, "step_accuracy")]) & set(ms[(b, ev, "step_accuracy")]))
        if common:
            d = [ms[(a, ev, "step_accuracy")][s] - ms[(b, ev, "step_accuracy")][s] for s in common]
            out["paired_across_seeds"][f"{ev}/{a}-minus-{b}"] = {"seeds": common, "step_diffs": [round(x, 2) for x in d], "mean": round(float(np.mean(d)), 2), "min": round(min(d), 2), "max": round(max(d), 2)}
(HERE / "masked_input_summary.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1)[:int(sys.argv[1]) if len(sys.argv) > 1 else 3000])
