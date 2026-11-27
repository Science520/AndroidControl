"""Stage B — instruction–action alignment.

Learns a contrastive pairing between
   query  = (screen, instruction)                      "what was asked, where"
   key    = (target crop, action features, state delta) "what was done"
on frozen Stage-A features. Episode-grouped K-fold cross-fitting gives every record an out-of-fold
alignment score (no record is scored by a model that trained on it):
   align_logit  = cos(q_i, k_i) / T
   align_rank   = percentile of the true key among `--negatives` random keys (1.0 = best)
Low scores flag misaligned / ambiguous pairs (e.g. an episode goal reused at a step it does not explain).
A model fit on all data exports q/k projections that Stage C uses as a joint intent-action space.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from engine.common import action_features, canonical_action, load_records, log, write_json


def build_inputs(rows, feat_dir: Path, use_step: bool):
    S = np.load(feat_dir / "screen_table.npy").astype(np.float32)
    sidx, nidx = np.load(feat_dir / "screen_idx.npy"), np.load(feat_dir / "next_idx.npy")
    instr = np.load(feat_dir / ("step_instr.npy" if use_step else "instr.npy")).astype(np.float32)
    crop = np.load(feat_dir / "crop.npy").astype(np.float32)
    D = S.shape[1]
    scr = np.where(sidx[:, None] >= 0, S[np.maximum(sidx, 0)], 0)
    nxt = np.where(nidx[:, None] >= 0, S[np.maximum(nidx, 0)], scr)
    act = np.stack([action_features(canonical_action(r)) for r in rows])
    Q = np.concatenate([scr, instr], 1)
    K = np.concatenate([crop, nxt - scr, act], 1)
    return Q, K, D


class Tower(nn.Module):
    def __init__(self, d_in, d_out=256):
        super().__init__()
        self.net = nn.Sequential(nn.LayerNorm(d_in), nn.Linear(d_in, 1024), nn.GELU(), nn.Dropout(0.1), nn.Linear(1024, d_out))

    def forward(self, x):
        return F.normalize(self.net(x), dim=-1)


def fit(Q, K, epochs, bs, device, seed=0):
    torch.manual_seed(seed)
    q_t, k_t = Tower(Q.shape[1]).to(device), Tower(K.shape[1]).to(device)
    log_t = nn.Parameter(torch.tensor(np.log(1 / 0.07), device=device))
    opt = torch.optim.AdamW(list(q_t.parameters()) + list(k_t.parameters()) + [log_t], lr=1e-3, weight_decay=0.05)
    Qt, Kt = torch.from_numpy(Q).to(device), torch.from_numpy(K).to(device)
    n = len(Q)
    steps = max(1, epochs * max(1, n // bs))
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, 1e-3, total_steps=steps)
    for _ in range(steps):
        b = torch.randint(0, n, (min(bs, n),), device=device)
        q, k = q_t(Qt[b]), k_t(Kt[b])
        logits = q @ k.T * log_t.exp().clamp(max=100)
        y = torch.arange(len(b), device=device)
        loss = (F.cross_entropy(logits, y) + F.cross_entropy(logits.T, y)) / 2
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    q_t.eval(); k_t.eval()
    return q_t, k_t, float(loss)


@torch.no_grad()
def project(tower, X, device, bs=8192):
    return torch.cat([tower(torch.from_numpy(X[i:i + bs]).to(device)) for i in range(0, len(X), bs)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", nargs="+", required=True)
    ap.add_argument("--features", required=True, help="Stage A output dir")
    ap.add_argument("--out", required=True)
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--batch", type=int, default=1024)
    ap.add_argument("--negatives", type=int, default=255)
    ap.add_argument("--use-step-instruction", action="store_true")
    a = ap.parse_args()
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    rows = load_records(a.records)
    Q, K, _ = build_inputs(rows, Path(a.features), a.use_step_instruction)
    n = len(rows)
    eps = np.array([f"{r['dataset_id']}:{r['episode_id']}" for r in rows])
    uniq = np.unique(eps)
    rng = np.random.default_rng(0)
    fold_of_ep = dict(zip(uniq, rng.integers(0, a.folds, len(uniq))))
    fold = np.array([fold_of_ep[e] for e in eps])
    logit, rank = np.zeros(n, np.float32), np.zeros(n, np.float32)
    for f in range(a.folds):
        tr, te = np.where(fold != f)[0], np.where(fold == f)[0]
        if len(te) == 0 or len(tr) < 8:
            continue
        q_t, k_t, loss = fit(Q[tr], K[tr], a.epochs, a.batch, dev, seed=f)
        q, k = project(q_t, Q[te], dev), project(k_t, K[te], dev)
        pos = (q * k).sum(-1)
        neg_idx = torch.randint(0, len(te), (len(te), a.negatives), device=dev)
        neg = torch.einsum("nd,nkd->nk", q, k[neg_idx])
        logit[te] = pos.cpu().numpy()
        rank[te] = (neg < pos[:, None]).float().mean(1).cpu().numpy()
        log(f"fold {f}: train {len(tr)} test {len(te)} loss {loss:.3f} mean-rank {rank[te].mean():.3f}")
    q_t, k_t, loss = fit(Q, K, a.epochs, a.batch, dev, seed=99)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    np.save(out / "align_logit.npy", logit); np.save(out / "align_rank.npy", rank)
    np.save(out / "q_proj.npy", project(q_t, Q, dev).half().cpu().numpy())
    np.save(out / "k_proj.npy", project(k_t, K, dev).half().cpu().numpy())
    np.save(out / "fold.npy", fold)
    torch.save({"q": q_t.state_dict(), "k": k_t.state_dict()}, out / "towers.pt")
    write_json(out / "summary.json", {
        "records": n, "folds": a.folds, "oof_mean_rank": float(rank.mean()),
        "oof_rank_quantiles": {str(p): float(np.quantile(rank, p)) for p in (0.05, 0.25, 0.5, 0.75)},
        "flag_misaligned_rank_lt_0.5": int((rank < 0.5).sum()), "instruction_field": "step_instruction" if a.use_step_instruction else "instruction"})
    log(f"OOF alignment mean rank {rank.mean():.3f} (chance 0.5); misaligned(<0.5): {(rank < 0.5).sum()}")


if __name__ == "__main__":
    main()
