"""Stage B (v2) — instruction–action alignment on step instructions.

key   = [pointer target-crop embedding, fixed action features]     (no state-delta: it encodes the screen itself)
query variants:
   instr         step instruction only            <- primary alignment score (cannot match by screen identity)
   screen+instr  screen and step instruction
   screen        screen only                      <- shortcut control: how much is explained without the instruction
Protocol: 5 episode-grouped folds over TRAIN (asserted disjoint) give out-of-fold scores for every train record;
a model fit on all train episodes scores the independent VALIDATION episodes.
Negatives: random (N in 15/63/255/1023), same-episode (all other steps of the episode), hard (keys of the records
whose screens are the nearest neighbours of the query screen, within the same evaluation set).
Calibration: softmax over {true key + negatives} at the learned temperature; ECE of top-1 confidence.
"""
import argparse

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from lib import ACTION_TYPES, DEV, V2, Data, episode_bootstrap, log, write_json


class Tower(nn.Module):
    def __init__(self, d_in, d_out=256):
        super().__init__()
        self.net = nn.Sequential(nn.LayerNorm(d_in), nn.Linear(d_in, 1024), nn.GELU(), nn.Dropout(0.1), nn.Linear(1024, d_out))

    def forward(self, x):
        return F.normalize(self.net(x), dim=-1)


def fit(Q, K, epochs, bs, seed):
    torch.manual_seed(seed)
    qt, kt = Tower(Q.shape[1]).to(DEV), Tower(K.shape[1]).to(DEV)
    lt = nn.Parameter(torch.tensor(np.log(1 / 0.07), device=DEV))
    opt = torch.optim.AdamW(list(qt.parameters()) + list(kt.parameters()) + [lt], lr=1e-3, weight_decay=0.05)
    n = len(Q); steps = max(1, epochs * max(1, n // bs)); sched = torch.optim.lr_scheduler.OneCycleLR(opt, 1e-3, total_steps=steps)
    for _ in range(steps):
        b = torch.randint(0, n, (min(bs, n),), device=DEV)
        lg = qt(Q[b]) @ kt(K[b]).T * lt.exp().clamp(max=100)
        y = torch.arange(len(b), device=DEV)
        loss = (F.cross_entropy(lg, y) + F.cross_entropy(lg.T, y)) / 2
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    return qt.eval(), kt.eval(), float(lt.exp().clamp(max=100))


@torch.no_grad()
def proj(t, X, bs=8192):
    return torch.cat([t(X[i:i + bs]) for i in range(0, len(X), bs)])


@torch.no_grad()
def score_set(q, k, temp, scr, eps, seed=0):
    """q,k: projections of one evaluation set. returns per-record metrics under each negative scheme."""
    n = len(q); g = torch.Generator(device=DEV).manual_seed(seed); out = {}
    pos = (q * k).sum(-1)

    def stats(neg_logits, valid=None):
        if valid is None:
            valid = torch.ones_like(neg_logits, dtype=torch.bool)
        better = ((neg_logits >= pos[:, None]) & valid).sum(1)
        cnt = valid.sum(1).clamp(min=1)
        lg = torch.cat([pos[:, None], neg_logits.masked_fill(~valid, -1e4)], 1) * temp
        conf = lg.softmax(1)
        return {"top1": (better == 0).float().cpu().numpy(), "mrr": (1.0 / (better + 1)).cpu().numpy(),
                "pct_rank": (1 - better / cnt).cpu().numpy(), "conf": conf.max(1).values.cpu().numpy(), "n_neg": cnt.cpu().numpy()}

    for N in (15, 63, 255, 1023):
        idx = torch.randint(0, n, (n, min(N, n - 1)), device=DEV, generator=g)
        idx = torch.where(idx == torch.arange(n, device=DEV)[:, None], (idx + 1) % n, idx)
        out[f"random{N}"] = stats(torch.einsum("nd,nkd->nk", q, k[idx]))
    # hard: neighbours by screen similarity
    Sx = torch.from_numpy(scr).to(DEV); kk = min(256, n)
    nn_idx = torch.cat([(Sx[i:i + 2048] @ Sx.T).topk(kk, 1).indices for i in range(0, n, 2048)])
    valid = nn_idx != torch.arange(n, device=DEV)[:, None]
    out["hard_screen_nn255"] = stats(torch.einsum("nd,nkd->nk", q, k[nn_idx]), valid)
    # same-episode
    u, inv = np.unique(eps, return_inverse=True); inv_t = torch.from_numpy(inv).to(DEV)
    order = np.argsort(inv, kind="stable"); starts = np.searchsorted(inv[order], np.arange(len(u))); lens = np.bincount(inv, minlength=len(u))
    L = int(lens.max()); pad = -np.ones((len(u), L), np.int64)
    for e in range(len(u)):
        pad[e, : lens[e]] = order[starts[e]: starts[e] + lens[e]]
    cand = torch.from_numpy(pad).to(DEV)[inv_t]
    valid = (cand >= 0) & (cand != torch.arange(n, device=DEV)[:, None])
    out["same_episode"] = stats(torch.einsum("nd,nkd->nk", q, k[cand.clamp(min=0)]), valid)
    out["_pos"] = pos.cpu().numpy()
    return out


def ece(conf, correct, bins=10):
    e = 0.0
    for lo in np.linspace(0, 1, bins + 1)[:-1]:
        m = (conf > lo) & (conf <= lo + 1 / bins)
        if m.any():
            e += m.mean() * abs(conf[m].mean() - correct[m].mean())
    return float(e)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--limit-episodes", type=int, default=None); ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--out", default=str(V2 / "B")); a = ap.parse_args()
    D = Data(a.limit_episodes); out = __import__("pathlib").Path(a.out); out.mkdir(parents=True, exist_ok=True)
    fold = D.episode_folds()
    K = torch.from_numpy(np.concatenate([D.crop, D.afeat], 1)).to(DEV)
    variants = {"instr": D.step, "screen+instr": np.concatenate([D.scr, D.step], 1), "screen": D.scr}
    n = len(D.rows); summary = {"records": n, "train": len(D.train), "validation": len(D.val), "folds": 5, "variants": {}}
    # fold integrity: no episode in both train-part and test-part of any fold
    integ = []
    for f in range(5):
        tr, te = D.train[fold[D.train] != f], D.train[fold[D.train] == f]
        shared = len(set(D.ep[tr]) & set(D.ep[te])); assert shared == 0
        integ.append({"fold": f, "fit_records": len(tr), "scored_records": len(te), "fit_episodes": len(set(D.ep[tr])), "scored_episodes": len(set(D.ep[te])), "shared_episodes": shared})
    summary["fold_integrity"] = integ
    summary["validation_episodes_in_any_fit"] = len(set(D.ep[D.val]) & set(D.ep[D.train]))
    for name, Qn in variants.items():
        Q = torch.from_numpy(Qn).to(DEV)
        per = {s: {} for s in ("oof_train", "validation")}
        store = {}
        for f in range(5):
            tr, te = D.train[fold[D.train] != f], D.train[fold[D.train] == f]
            qt, kt, temp = fit(Q[tr], K[tr], a.epochs, 1024, f)
            m = score_set(proj(qt, Q[te]), proj(kt, K[te]), temp, D.scr[te], D.ep[te], seed=f)
            for scheme, d in m.items():
                if scheme == "_pos":
                    store.setdefault("pos", np.zeros(n, np.float32))[te] = d; continue
                for metric, v in d.items():
                    store.setdefault(f"{scheme}/{metric}", np.zeros(n, np.float32))[te] = v
            log(f"{name} fold {f}: random255 top1 {m['random255']['top1'].mean():.3f} same-ep top1 {m['same_episode']['top1'].mean():.3f}")
        qt, kt, temp = fit(Q[D.train], K[D.train], a.epochs, 1024, 99)
        m = score_set(proj(qt, Q[D.val]), proj(kt, K[D.val]), temp, D.scr[D.val], D.ep[D.val], seed=99)
        for scheme, d in m.items():
            if scheme == "_pos":
                store["pos"][D.val] = d; continue
            for metric, v in d.items():
                store[f"{scheme}/{metric}"][D.val] = v
        res = {}
        for part, idx in (("oof_train", D.train), ("validation", D.val)):
            res[part] = {"records": len(idx), "episodes": len(set(D.ep[idx]))}
            for scheme in ("random15", "random63", "random255", "random1023", "hard_screen_nn255", "same_episode"):
                r = {}
                for metric in ("top1", "mrr", "pct_rank"):
                    mean, lo, hi = episode_bootstrap(store[f"{scheme}/{metric}"][idx], D.ep[idx])
                    r[metric] = [round(mean, 4), round(lo, 4), round(hi, 4)]
                nn_ = store[f"{scheme}/n_neg"][idx]
                r["mean_negatives"] = float(nn_.mean()); r["chance_top1"] = float((1 / (nn_ + 1)).mean())
                r["ece_top1_confidence"] = ece(store[f"{scheme}/conf"][idx], store[f"{scheme}/top1"][idx])
                r["mean_confidence"] = float(store[f"{scheme}/conf"][idx].mean())
                res[part][scheme] = r
            res[part]["by_action_type(random255 top1 | same_episode top1)"] = {
                ACTION_TYPES[c]: [int((D.y[idx] == c).sum()), round(float(store["random255/top1"][idx][D.y[idx] == c].mean()), 4), round(float(store["same_episode/top1"][idx][D.y[idx] == c].mean()), 4)]
                for c in np.unique(D.y[idx])}
        summary["variants"][name] = res
        np.savez(out / f"scores_{name.replace('+', '_')}.npz", **store)
        if name == "instr":
            np.save(out / "align_rank.npy", store["random255/pct_rank"]); np.save(out / "align_hard_rank.npy", store["hard_screen_nn255/pct_rank"])
            np.save(out / "align_logit.npy", store["pos"])
        if name == "screen+instr":
            np.save(out / "q_proj.npy", proj(qt, Q).half().cpu().numpy()); np.save(out / "k_proj.npy", proj(kt, K).half().cpu().numpy())
    np.save(out / "fold.npy", fold)
    write_json(out / "summary.json", summary)
    log("B done")


if __name__ == "__main__":
    main()
