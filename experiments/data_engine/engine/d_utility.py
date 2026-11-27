"""Stage D — relational utility estimation, selection, and fast probe benchmark.

Per-example signals (all computed without the evaluation episodes):
  quality      out-of-fold alignment rank (Stage B)
  difficulty   cross-fitted probe loss
  influence    TracIn-style dot(grad_i, mean grad_dev) of the probe's last layer (dev = half of validation episodes)
  contrast     # same_state_diff_intent + paraphrase edges (Stage C)
  conflict     # conflict edges (penalised)
  density      mean cosine to 10 nearest joint (q_proj) neighbours (redundancy, penalised)
U = sum_k w_k * z(signal_k). Selection = greedy on U with a redundancy discount and contrast-pair completion.

Benchmark: train a frozen-feature probe (action type + point) on each selection at matched budgets and
seeds; report accuracy on the held-out *eval* half of validation episodes. Minutes, not LoRA-hours,
so selection ideas can be screened before spending GPU time on VLM fine-tuning.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from engine.common import A2I, ACTION_TYPES, canonical_action, load_records, log, write_json

C = len(ACTION_TYPES)


def features(feat: Path, rows):
    S = np.load(feat / "screen_table.npy").astype(np.float32)
    sidx = np.load(feat / "screen_idx.npy")
    scr = np.where(sidx[:, None] >= 0, S[np.maximum(sidx, 0)], 0)
    X = np.concatenate([scr, np.load(feat / "instr.npy").astype(np.float32), np.load(feat / "step_instr.npy").astype(np.float32)], 1)
    acts = [canonical_action(r) for r in rows]
    y = np.array([A2I[a["type"]] for a in acts])
    xy = np.array([a["xy"] if a["xy"] is not None else [np.nan, np.nan] for a in acts], np.float32)
    return X, y, xy


class Probe(nn.Module):
    def __init__(self, d):
        super().__init__()
        self.body = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 512), nn.GELU(), nn.Dropout(0.2))
        self.cls, self.pt = nn.Linear(512, C), nn.Linear(512, 2)

    def forward(self, x):
        h = self.body(x)
        return self.cls(h), torch.sigmoid(self.pt(h)), h


def train_probe(X, y, xy, idx, dev, seed, epochs=60, weights=None):
    torch.manual_seed(seed)
    m = Probe(X.shape[1]).to(dev)
    opt = torch.optim.AdamW(m.parameters(), 1e-3, weight_decay=0.05)
    Xt, yt, pt = (torch.from_numpy(v[idx]).to(dev) for v in (X, y, xy))
    w = torch.ones(len(idx), device=dev) if weights is None else torch.from_numpy(weights[idx]).float().to(dev)
    has = ~torch.isnan(pt[:, 0])
    for _ in range(epochs * max(1, len(idx) // 256)):
        b = torch.randint(0, len(idx), (min(256, len(idx)),), device=dev)
        lo, p, _ = m(Xt[b])
        loss = (F.cross_entropy(lo, yt[b], reduction="none") * w[b]).mean()
        hb = has[b]
        if hb.any():
            loss = loss + 2 * F.l1_loss(p[hb], pt[b][hb])
        opt.zero_grad(); loss.backward(); opt.step()
    return m.eval()


@torch.no_grad()
def evaluate(m, X, y, xy, idx, dev, radius=0.14):
    lo, p, _ = m(torch.from_numpy(X[idx]).to(dev))
    pred = lo.argmax(1).cpu().numpy()
    yt = y[idx]
    acc = float((pred == yt).mean())
    bal = float(np.mean([(pred[yt == c] == c).mean() for c in np.unique(yt)]))
    t = yt == A2I["tap"]
    d = np.linalg.norm(p.cpu().numpy() - xy[idx], axis=1)
    step = float(np.mean((pred == yt) & (~t | (d <= radius))))  # type correct and (non-tap or tap within radius)
    return {"type_acc": acc, "balanced_acc": bal, "step_acc": step}


def zs(v):
    v = np.nan_to_num(v.astype(np.float64))
    return (v - v.mean()) / (v.std() + 1e-8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", nargs="+", required=True)
    ap.add_argument("--features", required=True)
    ap.add_argument("--align", required=True)
    ap.add_argument("--mine", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--budgets", nargs="+", type=float, default=[0.25, 0.5, 1.0])
    ap.add_argument("--seeds", nargs="+", type=int, default=[13, 37, 73])
    ap.add_argument("--weights", default='{"quality":1,"difficulty":0.5,"influence":1,"contrast":0.5,"conflict":-0.5,"density":-0.5}')
    a = ap.parse_args()
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    rows = load_records(a.records)
    X, y, xy = features(Path(a.features), rows)
    split = np.array([r.get("split") for r in rows])
    ep = np.array([f"{r['dataset_id']}:{r['episode_id']}" for r in rows])
    pool = np.where(np.isin(split, ["train", "unassigned"]))[0]
    val_eps = np.unique(ep[split == "validation"])
    rng = np.random.default_rng(0)
    dev_eps = set(rng.permutation(val_eps)[: len(val_eps) // 2])
    dev_idx = np.where((split == "validation") & np.isin(ep, list(dev_eps)))[0]
    eval_idx = np.where((split == "validation") & ~np.isin(ep, list(dev_eps)))[0]
    log(f"pool {len(pool)}, dev {len(dev_idx)} ({len(dev_eps)} eps), eval {len(eval_idx)} ({len(val_eps) - len(dev_eps)} eps)")

    # ---- signals
    quality = np.load(Path(a.align) / "align_rank.npy")
    fold = np.load(Path(a.align) / "fold.npy")
    difficulty = np.zeros(len(rows))
    for f in np.unique(fold[pool]):
        tr, te = pool[fold[pool] != f], pool[fold[pool] == f]
        m = train_probe(X, y, xy, tr, dev, seed=int(f))
        with torch.no_grad():
            lo, _, _ = m(torch.from_numpy(X[te]).to(dev))
            difficulty[te] = F.cross_entropy(lo, torch.from_numpy(y[te]).to(dev), reduction="none").cpu().numpy()
    m = train_probe(X, y, xy, pool, dev, seed=0)
    with torch.no_grad():  # last-layer gradient embedding g = (softmax - onehot) ⊗ h
        def gemb(idx):
            lo, _, h = m(torch.from_numpy(X[idx]).to(dev))
            r = lo.softmax(1) - F.one_hot(torch.from_numpy(y[idx]).to(dev), C).float()
            return torch.einsum("nc,nd->ncd", r, h).flatten(1)
        gdev = gemb(dev_idx).mean(0) if len(dev_idx) else None
        influence = np.concatenate([(gemb(pool[i:i + 4096]) @ gdev).cpu().numpy() for i in range(0, len(pool), 4096)]) if gdev is not None else np.zeros(len(pool))
    infl = np.zeros(len(rows)); infl[pool] = -influence  # negative dot => a gradient step on i lowers dev loss
    E = np.load(Path(a.mine) / "edges.npz")
    contrast, conflict = np.zeros(len(rows)), np.zeros(len(rows))
    for i, j, t in zip(E["i"], E["j"], E["type"]):
        if t in (0, 1):
            contrast[i] += 1; contrast[j] += 1
        elif t == 2:
            conflict[i] += 1; conflict[j] += 1
    partner = {}
    for i, j, t in zip(E["i"], E["j"], E["type"]):
        if t == 0:
            partner.setdefault(int(i), int(j)); partner.setdefault(int(j), int(i))
    Qp = torch.from_numpy(np.load(Path(a.align) / "q_proj.npy")[pool].astype(np.float32)).to(dev)
    density = np.zeros(len(rows))
    kk = min(11, len(pool))
    density[pool] = torch.cat([(Qp[s:s + 4096] @ Qp.T).topk(kk, 1).values[:, 1:].mean(1) for s in range(0, len(pool), 4096)]).cpu().numpy()
    sig = {"quality": quality, "difficulty": difficulty, "influence": infl, "contrast": np.log1p(contrast),
           "conflict": np.log1p(conflict), "density": density}
    W = json.loads(a.weights)
    U = sum(W[k] * zs(sig[k][pool]) for k in W)

    def relational_select(n):
        order = pool[np.argsort(-U)]
        chosen, mask = [], np.zeros(len(rows), bool)
        pos = {p: k for k, p in enumerate(pool)}
        maxsim = torch.full((len(pool),), -1.0, device=dev)
        for i in order:
            if len(chosen) >= n:
                break
            if mask[i] or maxsim[pos[i]] > 0.98:  # skip near-duplicates of already-chosen items
                continue
            for k in (i, partner.get(int(i))):
                if k is not None and not mask[k] and len(chosen) < n:
                    chosen.append(k); mask[k] = True
                    maxsim = torch.maximum(maxsim, Qp @ Qp[pos[k]])
        if len(chosen) < n:  # fill if redundancy filter was too strict
            rest = [i for i in order if not mask[i]][: n - len(chosen)]
            chosen += rest
        return np.array(chosen)

    selectors = {
        "random": lambda n, s: np.random.default_rng(s).choice(pool, n, replace=False),
        "quality": lambda n, s: pool[np.argsort(-quality[pool])[:n]],
        "influence": lambda n, s: pool[np.argsort(-infl[pool])[:n]],
        "relational": lambda n, s: relational_select(n),
    }
    results = []
    for b in a.budgets:
        n = max(8, int(round(b * len(pool))))
        for name, fn in selectors.items():
            if b >= 1.0 and name != "random":
                continue
            for s in a.seeds:
                idx = fn(n, s)
                r = evaluate(train_probe(X, y, xy, idx, dev, seed=s), X, y, xy, eval_idx, dev)
                results.append({"budget": b, "n": n, "selector": "all" if b >= 1.0 else name, "seed": s, **r})
        log(f"budget {b}: " + ", ".join(f"{k}={np.mean([r['type_acc'] for r in results if r['budget'] == b and r['selector'] == k]):.3f}"
                                          for k in sorted({r['selector'] for r in results if r['budget'] == b})))
    maj = float((y[eval_idx] == np.bincount(y[pool], minlength=C).argmax()).mean())
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    u_all = np.full(len(rows), np.nan); u_all[pool] = U
    np.save(out / "utility.npy", u_all)
    np.savez(out / "signals.npz", pool=pool, **{k: v[pool] for k, v in sig.items()})
    with open(out / "probe_results.jsonl", "w") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")
    agg = {}
    for r in results:
        k = f"{r['budget']}/{r['selector']}"
        agg.setdefault(k, []).append(r)
    write_json(out / "summary.json", {
        "pool": len(pool), "dev_records": len(dev_idx), "eval_records": len(eval_idx), "majority_baseline_type_acc": maj,
        "signal_correlations": {f"{k1}~{k2}": float(np.corrcoef(zs(sig[k1][pool]), zs(sig[k2][pool]))[0, 1])
                                for k1 in sig for k2 in sig if k1 < k2},
        "probe": {k: {m_: [float(np.mean([r[m_] for r in v])), float(np.std([r[m_] for r in v]))] for m_ in ("type_acc", "balanced_acc", "step_acc")}
                  for k, v in agg.items()}})
    log(f"majority baseline {maj:.3f}; results -> {out}/summary.json")


if __name__ == "__main__":
    main()
