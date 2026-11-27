"""Three-seed aggregation of the masked-input LoRA runs (CPU, read-only on runs/). Writes phase2/masked_input_summary.json.
Seeds are NOT pooled as independent episodes: per-step scores are averaged over seeds first, then episodes are resampled."""
import collections, json, pathlib
import numpy as np
P = pathlib.Path(__file__).resolve().parent; RUNS = P.parent / "lora" / "runs"; SEEDS = [20261125, 20261126, 20261127]; MAIN = ["screen", "goal_history", "step"]
CELLS = ["screen_alone", "needs_goal", "needs_history_given_goal", "needs_step_instruction", "unresolved_by_probe"]


def boot(v, eps, n=4000, seed=0):
    v = np.asarray(v, float); u, inv = np.unique(eps, return_inverse=True); s = np.bincount(inv, v, len(u)); c = np.bincount(inv, minlength=len(u))
    b = np.random.default_rng(seed).integers(0, len(u), (n, len(u))); m = s[b].sum(1) / c[b].sum(1)
    return [round(100 * float(v.mean()), 1), round(100 * float(np.quantile(m, .025)), 1), round(100 * float(np.quantile(m, .975)), 1)]


def load(c, s):
    d = RUNS / f"{c}_seed{s}"
    if not (d / "result.json").exists(): return None
    r = json.loads((d / "result.json").read_text()); assert r["completed"] and r["optimizer_steps"] == 2000
    r["pred"] = {k: [json.loads(l) for l in (d / f"predictions_{k}.jsonl").read_text().splitlines()] for k in ("validation", "probe_labelled")}; return r


R = {(c, s): load(c, s) for c in MAIN + ["goal"] for s in SEEDS}; R = {k: v for k, v in R.items() if v}
seeds_of = lambda c: [s for s in SEEDS if (c, s) in R]
KEYS = ["step_accuracy", "action_type_accuracy", "balanced_accuracy", "macro_f1", "strict_validity", "episode_macro_step_accuracy"]
out = {"seeds_available": {c: seeds_of(c) for c in MAIN + ["goal"]}, "note": "step/type intervals: episode bootstrap of the seed-averaged per-step score; sd: across seeds (n-1)", "per_seed": {}, "across_seeds": {}, "paired": {}, "per_action": {}, "learning_curves": {}, "by_probe_cell": {}, "matched_quantities": {}, "goal_only_diagnostic": {}}
for (c, s), r in R.items():
    row = {"final_validation_loss": round(r["final_validation_loss"], 4), "training_loss_last_50": round(r["training_loss_last_50_mean"], 4), "train_seconds": round(r["train_seconds"]), "total_seconds": round(r["total_seconds"]), "peak_torch_memory_gib": round(r["peak_gpu_memory_bytes"] / 2**30, 2)}
    for ev in ("validation", "probe_labelled"):
        m = r["metrics"][ev]; row[ev] = {k: round(100 * m[k], 1) for k in KEYS} | {"pointer_error_median": round(m["coordinate_error_median"], 3), "pointer_error_mean": round(m["coordinate_error_mean_when_both_pointer"], 3)}
    out["per_seed"][f"{c}/seed{s}"] = row
    out["learning_curves"][f"{c}/seed{s}"] = {"validation_loss": [[x["step"], round(x["validation_loss"], 4)] for x in r["validation_loss_curve"]]}
    out["matched_quantities"][f"{c}/seed{s}"] = {k: r[k] for k in ("optimizer_steps", "image_exposures", "nonpadding_tokens", "supervised_tokens")}


def stack(c, ev, key):  # seeds x steps, aligned on source_id
    ps = [R[(c, s)]["pred"][ev] for s in seeds_of(c)]; ids = [x["source_id"] for x in ps[0]]; assert all([x["source_id"] for x in p] == ids for p in ps)
    return np.array([[float(x[key]) for x in p] for p in ps]), [x["episode_id"] for x in ps[0]], ps[0]


for c in MAIN + ["goal"]:
    if not seeds_of(c): continue
    for ev in ("validation", "probe_labelled"):
        a = {"seeds": seeds_of(c)}
        for k in KEYS + ["pointer_error_median"]:
            v = [out["per_seed"][f"{c}/seed{s}"][ev][k] for s in seeds_of(c)]; a[k] = {"values": v, "mean": round(float(np.mean(v)), 2 if "error" not in k else 3), "sd": round(float(np.std(v, ddof=1)), 2 if "error" not in k else 3) if len(v) > 1 else None}
        for nm, key in (("step_accuracy", "step_correct"), ("action_type_accuracy", "type_correct")):
            m, eps, _ = stack(c, ev, key); a[nm]["seed_mean_episode_bootstrap"] = boot(m.mean(0), eps)
        v = [out["per_seed"][f"{c}/seed{s}"]["final_validation_loss"] for s in seeds_of(c)]; a["final_validation_loss"] = {"values": v, "mean": round(float(np.mean(v)), 4), "sd": round(float(np.std(v, ddof=1)), 4) if len(v) > 1 else None}
        out["across_seeds"][f"{c}/{ev}"] = a
    m, eps, p0 = stack(c, "validation", "step_correct"); t, _, _ = stack(c, "validation", "type_correct"); types = np.array([x["truth_type"] for x in p0])
    out["per_action"][c] = {}
    for ty in sorted(set(types)):
        k = types == ty; out["per_action"][c][str(ty)] = {"support": int(k.sum()), "step_accuracy_per_seed": [round(100 * float(x[k].mean()), 1) for x in m], "step_accuracy_mean": round(100 * float(m[:, k].mean()), 1), "type_recall_mean": round(100 * float(t[:, k].mean()), 1)}
    m, _, p0 = stack(c, "probe_labelled", "step_correct"); cell = np.array([x["probe_cell"] for x in p0])
    out["by_probe_cell"][c] = {k: {"n": int((cell == k).sum()), "step_accuracy_per_seed": [round(100 * float(x[cell == k].mean()), 1) for x in m], "mean": round(100 * float(m[:, cell == k].mean()), 1)} for k in CELLS}
    vl = np.array([[x[1] for x in out["learning_curves"][f"{c}/seed{s}"]["validation_loss"]] for s in seeds_of(c)]); st = [x[0] for x in out["learning_curves"][f"{c}/seed{seeds_of(c)[0]}"]["validation_loss"]]
    out["learning_curves"][f"{c}/mean"] = {"steps": st, "validation_loss_mean": [round(float(x), 4) for x in vl.mean(0)], "validation_loss_sd": [round(float(x), 4) for x in vl.std(0, ddof=1)] if len(vl) > 1 else None,
                                           "drop_over_last_500_updates": round(float(vl.mean(0)[-3] - vl.mean(0)[-1]), 4)}
PAIRS = [("goal_history", "screen"), ("step", "screen"), ("step", "goal_history"), ("goal", "screen"), ("goal_history", "goal")]
for a, b in PAIRS:
    common = [s for s in seeds_of(a) if s in seeds_of(b)]
    if not common: continue
    for ev in ("validation", "probe_labelled"):
        row = {"seeds": common}
        for nm, key in (("step", "step_correct"), ("type", "type_correct")):
            xa = np.array([[float(x[key]) for x in R[(a, s)]["pred"][ev]] for s in common]); xb = np.array([[float(x[key]) for x in R[(b, s)]["pred"][ev]] for s in common]); eps = [x["episode_id"] for x in R[(a, common[0])]["pred"][ev]]
            assert [x["source_id"] for x in R[(a, common[0])]["pred"][ev]] == [x["source_id"] for x in R[(b, common[0])]["pred"][ev]]
            row[nm] = {"seed_mean_diff_episode_bootstrap": boot((xa - xb).mean(0), eps), "per_seed_diff": [round(100 * float(d.mean()), 1) for d in (xa - xb)]}
        (out["goal_only_diagnostic"] if "goal" in (a, b) else out["paired"])[f"{ev}/{a}-minus-{b}"] = row
# probe agreement, screen-only VLM, seed-averaged
m, _, p0 = stack("screen", "probe_labelled", "step_correct"); cell = np.array([x["probe_cell"] for x in p0]); v = m.mean(0); a, b = v[cell == "screen_alone"], v[cell != "screen_alone"]; rng = np.random.default_rng(0)
d = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(4000)]
out["probe_agreement_screen_only_vlm_screen_alone_minus_other"] = {"seed_mean": [round(100 * float(a.mean() - b.mean()), 1), round(100 * float(np.quantile(d, .025)), 1), round(100 * float(np.quantile(d, .975)), 1)],
                                                                   "per_seed": [round(100 * float(x[cell == "screen_alone"].mean() - x[cell != "screen_alone"].mean()), 1) for x in m]}
# seed-to-seed agreement of per-step correctness (how much of the variation is per-step noise)
out["seed_agreement_per_step"] = {c: round(float(np.mean([(stack(c, "validation", "step_correct")[0][i] == stack(c, "validation", "step_correct")[0][j]).mean() for i in range(len(seeds_of(c))) for j in range(i)])), 3) for c in MAIN + ["goal"] if len(seeds_of(c)) > 1}
(P / "masked_input_summary.json").write_text(json.dumps(out, indent=1))
for k in ("across_seeds", "paired", "goal_only_diagnostic", "per_action", "by_probe_cell"):
    print("\n##", k)
    for a, b in out[k].items(): print(a, json.dumps(b))
print({k: v for k, v in out["learning_curves"].items() if k.endswith("mean")}); print(out["probe_agreement_screen_only_vlm_screen_alone_minus_other"], out["seed_agreement_per_step"], out["matched_quantities"])
