"""Stage D (v2) — utility signals, selectors, frozen-feature probe benchmark (no LoRA).

Signals on train (none uses the eval half of validation):
  quality     out-of-fold instruction->action alignment percentile (Stage B, instruction-only query)
  difficulty  cross-fitted probe loss (episode folds from Stage B)
  influence   -dot(last-layer grad_i, mean grad over validation DEV half)   (TracIn-style, single checkpoint)
  contrast    weighted # paraphrase / different-intent candidates (identical or near-identical state = 1, embedding-only = 0.25)
  conflict    # instruction-conflict candidates
  density     mean cosine to 10 nearest neighbours in the Stage-B joint space
Selectors at equal record budgets: random, quality, difficulty, diversity (k-center greedy), pair_preserving (whole
candidate pairs sampled without learned utility), relational (utility + redundancy filter + pair completion).
Exact Weasel is NOT run (see utility_feasibility_report.md).
Evaluation: validation EVAL half (independent episodes), 3 seeds, episode bootstrap CIs, paired difference vs random.
Two probes: LL = screen + step instruction; HL = screen + episode goal.
"""
import argparse
import json

import numpy as np
import torch
import torch.nn.functional as F

from lib import C, DEV, V2, Data, episode_bootstrap, log, probe_correct, train_probe, write_json


def zs(v):
    v = np.nan_to_num(np.asarray(v, float)); return (v - v.mean()) / (v.std() + 1e-8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--limit-episodes", type=int, default=None)
    ap.add_argument("--budgets", nargs="+", type=float, default=[0.02, 0.05, 0.10, 0.25]); ap.add_argument("--seeds", nargs="+", type=int, default=[13, 37, 73])
    ap.add_argument("--B", default=str(V2 / "B")); ap.add_argument("--C", default=str(V2 / "C")); ap.add_argument("--out", default=str(V2 / "D")); ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--weights", default='{"quality":1,"difficulty":0.5,"influence":1,"contrast":0.5,"conflict":-0.5,"density":-0.5}')
    a = ap.parse_args(); P = __import__("pathlib").Path
    D = Data(a.limit_episodes); out = P(a.out); out.mkdir(parents=True, exist_ok=True)
    pool, n = D.train, len(D.rows); pos = -np.ones(n, np.int64); pos[pool] = np.arange(len(pool))
    y = torch.from_numpy(D.y).to(DEV); xy = torch.from_numpy(D.xy).to(DEV)
    X = {"LL": torch.from_numpy(np.concatenate([D.scr, D.step], 1)).to(DEV), "HL": torch.from_numpy(np.concatenate([D.scr, D.goal], 1)).to(DEV)}
    sub = lambda arr: np.load(arr)  # Stage B output is aligned to the same record list
    quality, fold = sub(P(a.B) / "align_rank.npy"), D.episode_folds()
    # ---- signals (LL probe)
    difficulty = np.zeros(n)
    for f in range(5):
        tr_, te_ = pool[fold[pool] != f], pool[fold[pool] == f]
        difficulty[te_] = probe_correct(train_probe(X["LL"], y, xy, tr_, f, a.epochs), X["LL"], y, xy, te_)[2]
    m = train_probe(X["LL"], y, xy, pool, 0, a.epochs)
    with torch.no_grad():
        def gemb(idx):
            it = torch.from_numpy(idx).to(DEV); lo, _, h = m(X["LL"][it])
            return torch.einsum("nc,nd->ncd", lo.softmax(1) - F.one_hot(y[it], C).float(), h).flatten(1)
        gdev = gemb(D.val_dev).mean(0)
        infl = np.zeros(n); infl[pool] = -np.concatenate([(gemb(pool[i:i + 4096]) @ gdev).cpu().numpy() for i in range(0, len(pool), 4096)])
    E = {k: v for k, v in np.load(P(a.C) / "edges.npz").items()}  # materialise: NpzFile re-reads on every access
    contrast, conflict = np.zeros(n), np.zeros(n)
    pair_mask = np.isin(E["type"], [0, 1]) & (E["tier"] <= 2)
    w = np.where(E["tier"] <= 1, 1.0, 0.25)
    np.add.at(contrast, E["i"][pair_mask], w[pair_mask]); np.add.at(contrast, E["j"][pair_mask], w[pair_mask])
    cm = E["type"] == 3
    np.add.at(conflict, E["i"][cm], 1); np.add.at(conflict, E["j"][cm], 1)
    Qp = torch.from_numpy(sub(P(a.B) / "q_proj.npy")[pool].astype(np.float32)).to(DEV)
    density = np.zeros(n); kk = min(11, len(pool))
    density[pool] = torch.cat([(Qp[s:s + 4096] @ Qp.T).topk(kk, 1).values[:, 1:].mean(1) for s in range(0, len(pool), 4096)]).cpu().numpy()
    sig = {"quality": quality, "difficulty": difficulty, "influence": infl, "contrast": np.log1p(contrast), "conflict": np.log1p(conflict), "density": density}
    W = json.loads(a.weights); U = sum(W[k] * zs(sig[k][pool]) for k in W)
    # candidate pairs for pair-based selectors: strongest state tier first
    strong = np.where(pair_mask & (E["tier"] <= 1))[0]; weak = np.where(pair_mask & (E["tier"] == 2))[0]
    partner = {}
    for e in np.concatenate([strong, weak]):
        i, j = int(E["i"][e]), int(E["j"][e]); partner.setdefault(i, j); partner.setdefault(j, i)

    def sel_diversity(k, seed):
        g = torch.Generator(device=DEV).manual_seed(seed); first = int(torch.randint(0, len(pool), (1,), device=DEV, generator=g))
        chosen = [first]; mind = 1 - Qp @ Qp[first]
        for _ in range(k - 1):
            c = int(mind.argmax()); chosen.append(c); mind = torch.minimum(mind, 1 - Qp @ Qp[c])
        return pool[np.array(chosen)]

    def sel_pairs(k, seed):
        rng = np.random.default_rng(seed); chosen, mask, n_pair = [], np.zeros(n, bool), 0
        for grp in (strong, weak):
            for e in rng.permutation(grp):
                if len(chosen) + 2 > k:
                    break
                i, j = int(E["i"][e]), int(E["j"][e])
                if not mask[i] and not mask[j]:
                    chosen += [i, j]; mask[i] = mask[j] = True; n_pair += 1
        rest = rng.permutation(pool[~mask[pool]])[: k - len(chosen)]
        return np.concatenate([np.array(chosen, dtype=np.int64), rest]), {"pairs": n_pair, "random_fill": int(len(rest))}

    def sel_relational(k):
        order = pool[np.argsort(-U)]; chosen, mask = [], np.zeros(n, bool); maxsim = torch.full((len(pool),), -1.0, device=DEV); n_pair = 0
        for i in order:
            if len(chosen) >= k:
                break
            if mask[i] or maxsim[pos[i]] > 0.98:
                continue
            pj = partner.get(int(i))
            for c_, kx in enumerate((int(i), pj)):
                if kx is not None and not mask[kx] and len(chosen) < k:
                    chosen.append(kx); mask[kx] = True; maxsim = torch.maximum(maxsim, Qp @ Qp[pos[kx]]); n_pair += c_
        if len(chosen) < k:
            chosen += [int(i) for i in order if not mask[i]][: k - len(chosen)]
        return np.array(chosen), {"completed_pairs": n_pair}

    ev = D.val_eval; strict = D.near_train[ev] > 10
    results, selections, notes = [], {}, {}
    for b in list(a.budgets) + [1.0]:
        k = max(16, int(round(b * len(pool))))
        names = ["all"] if b >= 1 else ["random", "quality", "difficulty", "diversity", "pair_preserving", "relational"]
        for name in names:
            for s in a.seeds:
                det = name in ("quality", "difficulty", "relational", "all")
                if name == "all": idx = pool
                elif name == "random": idx = np.random.default_rng(s).choice(pool, k, replace=False)
                elif name == "quality": idx = pool[np.argsort(-quality[pool])[:k]]
                elif name == "difficulty": idx = pool[np.argsort(-difficulty[pool])[:k]]
                elif name == "diversity": idx = sel_diversity(k, s)
                elif name == "pair_preserving": idx, notes[f"{b}/{name}/{s}"] = sel_pairs(k, s)
                elif name == "relational":
                    if s == a.seeds[0]: rel_idx, notes[f"{b}/{name}"] = sel_relational(k)
                    idx = rel_idx
                assert len(np.unique(idx)) == len(idx) and set(D.split[idx]) == {"train"}
                selections[f"{b}/{name}/{s}"] = idx
                for mode in ("LL", "HL"):
                    t, st, _ = probe_correct(train_probe(X[mode], y, xy, idx, s, a.epochs), X[mode], y, xy, ev)
                    results.append({"budget": b, "selector": name, "seed": s, "mode": mode, "n": int(len(idx)), "deterministic_selection": det, "type": t, "step": st})
            log(f"budget {b} {name}: LL step {np.mean([r['step'].mean() for r in results if r['budget'] == b and r['selector'] == name and r['mode'] == 'LL']):.3f} "
                f"HL step {np.mean([r['step'].mean() for r in results if r['budget'] == b and r['selector'] == name and r['mode'] == 'HL']):.3f}")
    # ---- aggregate with episode bootstrap; paired difference vs random
    table = {}
    for mode in ("LL", "HL"):
        for b in sorted({r["budget"] for r in results}):
            for name in sorted({r["selector"] for r in results if r["budget"] == b}):
                rs = [r for r in results if r["budget"] == b and r["selector"] == name and r["mode"] == mode]
                row = {"n_train_records": rs[0]["n"], "seeds": len(rs)}
                for metric in ("type", "step"):
                    v = np.mean([r[metric] for r in rs], 0)
                    row[f"{metric}_acc"] = [round(x, 4) for x in episode_bootstrap(v, D.ep[ev])]
                    row[f"{metric}_acc_strict_subset"] = round(float(v[strict].mean()), 4)
                    row[f"{metric}_seed_sd"] = round(float(np.std([r[metric].mean() for r in rs])), 4)
                    if b < 1 and name != "random":
                        base = np.mean([r[metric] for r in results if r["budget"] == b and r["selector"] == "random" and r["mode"] == mode], 0)
                        row[f"{metric}_diff_vs_random"] = [round(x, 4) for x in episode_bootstrap(v - base, D.ep[ev])]
                table[f"{mode}/{b}/{name}"] = row
    maj = int(np.bincount(D.y[pool], minlength=C).argmax())
    np.savez(out / "signals.npz", pool=pool, utility=U, **{k: v[pool] for k, v in sig.items()})
    np.savez(out / "selections.npz", **{k.replace("/", "|"): v for k, v in selections.items()})
    write_json(out / "summary.json", {
        "train_pool_records": len(pool), "train_pool_episodes": len(set(D.ep[pool])), "influence_dev_records": len(D.val_dev), "influence_dev_episodes": len(set(D.ep[D.val_dev])),
        "eval_records": len(ev), "eval_episodes": len(set(D.ep[ev])), "eval_strict_records(no train screen within 10 dHash bits)": int(strict.sum()),
        "majority_type_acc_on_eval": float((D.y[ev] == maj).mean()), "tap_radius": 0.14, "utility_weights": W,
        "signal_correlations": {f"{k1}~{k2}": round(float(np.corrcoef(sig[k1][pool], sig[k2][pool])[0, 1]), 3) for k1 in sig for k2 in sig if k1 < k2},
        "pair_candidates": {"strong_state_pairs": int(len(strong)), "embedding_only_pairs": int(len(weak))}, "selection_notes": notes,
        "weasel": "not run", "format": "[mean, CI95 low, CI95 high] from 2000 episode-level bootstrap resamples of the seed-averaged per-record score", "probe": table})
    log("D done")


if __name__ == "__main__":
    main()
