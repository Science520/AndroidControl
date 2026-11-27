"""Frozen-feature PILOT (CPU, small MLP probes on cached embeddings; no VLM training, no GPU, no test data).

Question: at matched record budgets, does choosing train steps by INPUT SUFFICIENCY change probe accuracy,
beyond what the induced change in action-type mix explains?

Protocol
  held-out = train episode fold 0 (never used for selection or labels);  pool = folds 1-4
  sufficiency labels on the pool by 4-fold episode cross-fitting INSIDE the pool:
      S (screen only), S+L (screen + step instruction), S+G (screen + goal), S+G+H3 (+ 3 steps of history)
  policies evaluated:  LL = S+L features;  HL = S+G+H3 features
  selectors (uniform within the named set, random fill if the set is too small):
      random | screen_sufficient | screen_insufficient | decisive (S wrong, full-input probe right) | half_decisive
      history_decisive (HL only: S+G wrong, S+G+H3 right; half of budget, rest random)
  every non-random selector has a 'type_matched' control: random records with the SAME action-type histogram
  evaluation: held-out fold (overall / screen-insufficient / screen-sufficient subsets, split by an S-only probe
              trained on the pool) and the official validation pool; 3 seeds; episode bootstrap; paired vs random
"""
import json
import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "v2"))
import os
from lib import DEV, Data, episode_bootstrap, probe_correct, train_probe  # noqa: E402

LIM = int(os.environ.get("LIMIT", 0)) or None; EPOCHS = int(os.environ.get("EPOCHS", 40)); TAG = "_smoke" if LIM else ""
assert LIM or os.environ.get("GUI_GPU_LEASE"), "needs a v3 GPU lease"
torch.set_num_threads(4)
D = Data(LIM); n = len(D.rows); fold = D.episode_folds(); tr = D.train
held, pool = tr[fold[tr] == 0], tr[fold[tr] != 0]
y = torch.from_numpy(D.y).to(DEV); xy = torch.from_numpy(D.xy).to(DEV)
hist = []
for k in range(3):
    p = D.prev[k]; has = (p >= 0)[:, None].astype(np.float32)
    hist.append(np.concatenate([D.scr[np.maximum(p, 0)] * has, D.afeat[np.maximum(p, 0)] * has, has], 1))
X = {"S": torch.from_numpy(D.scr), "S+L": torch.from_numpy(np.concatenate([D.scr, D.step], 1)), "S+G": torch.from_numpy(np.concatenate([D.scr, D.goal], 1)),
     "S+G+H3": torch.from_numpy(np.concatenate([D.scr, D.goal] + hist, 1))}
X = {k: v.to(DEV) for k, v in X.items()}
lab = {}
for name in X:
    st = np.zeros(n, np.float32)
    for f in (1, 2, 3, 4):
        a, b = pool[fold[pool] != f], pool[fold[pool] == f]
        st[b] = probe_correct(train_probe(X[name], y, xy, a, f, EPOCHS), X[name], y, xy, b)[1]
    lab[name] = st; print("pool OOF", name, round(float(st[pool].mean()), 4), flush=True)
s_model = train_probe(X["S"], y, xy, pool, 0, EPOCHS)
s_held = probe_correct(s_model, X["S"], y, xy, held)[1]; s_val = probe_correct(s_model, X["S"], y, xy, D.val)[1]
EV = {"heldout_all": held, "heldout_screen_insufficient": held[s_held == 0], "heldout_screen_sufficient": held[s_held == 1],
      "validation_all": D.val, "validation_screen_insufficient": D.val[s_val == 0]}
out = {"pool_records": int(len(pool)), "pool_episodes": int(len(set(D.ep[pool]))), "eval_sizes": {k: [int(len(v)), int(len(set(D.ep[v])))] for k, v in EV.items()},
       "pool_oof_step_acc": {k: round(float(v[pool].mean()), 4) for k, v in lab.items()}}


def pick(mask, k, rng, frac=1.0):
    cand = pool[mask[pool]]; m = min(int(round(k * frac)), len(cand)); a = rng.choice(cand, m, replace=False)
    rest = np.setdiff1d(pool, a); return np.concatenate([a, rng.choice(rest, k - m, replace=False)]), m


def type_matched(idx, rng):
    sel = []
    for t in np.unique(D.y[idx]):
        c = pool[D.y[pool] == t]; sel.append(rng.choice(c, int((D.y[idx] == t).sum()), replace=False))
    return np.concatenate(sel)


S = lab["S"] == 1
ARMS = os.environ.get("ARMS", "pilot")  # "pilot" = original arms (unchanged); "agreement" = agreement-only control
modes = {"LL": ("S+L", {"screen_sufficient": (S, 1.0), "screen_insufficient": (~S, 1.0), "decisive": (~S & (lab["S+L"] == 1), 1.0), "half_decisive": (~S & (lab["S+L"] == 1), 0.5)}),
         "HL": ("S+G+H3", {"screen_sufficient": (S, 1.0), "screen_insufficient": (~S, 1.0), "decisive": (~S & (lab["S+G+H3"] == 1), 1.0), "half_decisive": (~S & (lab["S+G+H3"] == 1), 0.5),
                           "half_history_decisive": ((lab["S+G"] == 0) & (lab["S+G+H3"] == 1), 0.5)})}
if ARMS == "agreement":
    # Same pool, labels, budgets, seeds, probes and evaluation as the pilot. Only the selector sets differ.
    #   agreement               full-input probe right, screen-only probe ignored (ordinary model-agreement filter)
    #   agree_screen_sufficient full-input probe right AND screen-only probe right (agreement without instruction dependence)
    #   decisive                full-input probe right AND screen-only probe wrong (as in the pilot)
    modes = {m: (f, {"decisive": d["decisive"], "agreement": (lab[f] == 1, 1.0), "agree_screen_sufficient": (S & (lab[f] == 1), 1.0)}) for m, (f, d) in modes.items()}
    TAG = "_agreement" + TAG
out["arms"] = ARMS
out["set_sizes(share of pool)"] = {f"{m}/{k}": round(float(v[0][pool].mean()), 4) for m, (_, d) in modes.items() for k, v in d.items()}
res = {}
for mode, (feat, sels) in modes.items():
    for b in (0.05, 0.10, 0.25):
        k = int(round(b * len(pool))); per = {}
        for s in (13, 37, 73):
            rng = np.random.default_rng(s); choices = {"random": rng.choice(pool, k, replace=False)}
            for name, (mask, frac) in sels.items():
                idx, m = pick(mask, k, np.random.default_rng(s + 1), frac); choices[name] = idx; choices[name + "|type_matched"] = type_matched(idx, np.random.default_rng(s + 2))
                per.setdefault(name + "/from_set", []).append(m / k)
            if ARMS == "agreement":  # agreement-only with EXACTLY decisive's action-type histogram, and the reverse is not needed
                r3 = np.random.default_rng(s + 3); parts = []; amask = sels["agreement"][0]
                for t in np.unique(D.y[choices["decisive"]]):
                    need = int((D.y[choices["decisive"]] == t).sum()); c = pool[amask[pool] & (D.y[pool] == t)]
                    a = r3.choice(c, min(need, len(c)), replace=False)
                    if len(a) < need: a = np.concatenate([a, r3.choice(np.setdiff1d(pool[D.y[pool] == t], a), need - len(a), replace=False)])
                    parts.append(a)
                choices["agreement|decisive_types"] = np.concatenate(parts)
            for name, idx in choices.items():
                assert len(np.unique(idx)) == len(idx) == k and set(D.split[idx]) == {"train"} and not np.isin(idx, held).any()
                mdl = train_probe(X[feat], y, xy, idx, s, EPOCHS)
                for en, ei in EV.items():
                    per.setdefault((name, en), []).append(probe_correct(mdl, X[feat], y, xy, ei)[1])
        res[f"{mode}/{b}/_selection_stats"] = {nm: {"records": int(len(ix)), "distinct_screens": int(len(np.unique(D.sidx[ix]))), "step_instruction_words": int(sum(len(D.text[i].split()) for i in ix)),
                                                     "action_type_counts": np.bincount(D.y[ix], minlength=int(D.y.max()) + 1).tolist(), "share_from_named_set": float(np.mean(per.get(nm + "/from_set", [float("nan")])))}
                                                for nm, ix in choices.items()}  # last seed
        for (key, v) in list(per.items()):
            if isinstance(key, str): continue
            name, en = key; m = np.mean(v, 0); row = {"step_acc": [round(z, 4) for z in episode_bootstrap(m, D.ep[EV[en]])]}
            if name != "random":
                row["diff_vs_random"] = [round(z, 4) for z in episode_bootstrap(m - np.mean(per[("random", en)], 0), D.ep[EV[en]])]
                for ref in ("agreement", "agreement|decisive_types", "agree_screen_sufficient"):
                    if ARMS == "agreement" and name == "decisive":
                        row["decisive_minus_" + ref] = [round(z, 4) for z in episode_bootstrap(m - np.mean(per[(ref, en)], 0), D.ep[EV[en]])]
                if "|" not in name:
                    row["diff_vs_own_type_matched_control"] = [round(z, 4) for z in episode_bootstrap(m - np.mean(per[(name + "|type_matched", en)], 0), D.ep[EV[en]])]
            res[f"{mode}/{b}/{name}/{en}"] = row
        print(mode, b, {nm: res[f"{mode}/{b}/{nm}/heldout_all"]["step_acc"][0] for nm in ["random"] + list(sels)}, flush=True)
        (HERE / f"sufficiency_selection_pilot{TAG}.json").write_text(json.dumps({**out, "format": "[mean, CI95 low, CI95 high], episode bootstrap of 3-seed mean", "results": res}, indent=1))
print("PILOT_DONE")
