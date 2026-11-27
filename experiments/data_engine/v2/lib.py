"""Shared loaders for the v2 stages."""
import json
import sys
from pathlib import Path

import numpy as np
import torch

DE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DE))
from engine.common import A2I, ACTION_TYPES, action_features, actions_equivalent, canonical_action, log  # noqa: E402,F401

V2 = DE / "v2"
DEV = "cuda" if torch.cuda.is_available() else "cpu"


class Data:
    def __init__(self, limit_episodes=None):
        A = V2 / "A"
        rows = [json.loads(l) for l in open(A / "records.jsonl")]
        keep = np.arange(len(rows))
        if limit_episodes:  # CPU smoke tests: first N train episodes + all validation
            eps = []
            for r in rows:
                if r["split"] == "train" and r["episode_id"] not in eps:
                    eps.append(r["episode_id"])
                    if len(eps) >= limit_episodes:
                        break
            eps = set(eps)
            keep = np.array([i for i, r in enumerate(rows) if r["split"] == "validation" or r["episode_id"] in eps])
        self.keep = keep
        self.rows = [rows[i] for i in keep]
        n = len(self.rows)
        self.S = np.load(A / "screen_table.npy", mmap_mode="r")
        self.sidx, self.nidx = np.load(A / "screen_idx.npy")[keep], np.load(A / "next_idx.npy")[keep]
        self.step = np.load(A / "step_instr.npy")[keep].astype(np.float32)
        self.goal = np.load(A / "goal_instr.npy")[keep].astype(np.float32)
        self.crop = np.load(A / "crop.npy")[keep].astype(np.float32)
        prev = np.load(A / "prev_record_idx.npy")[:, keep]
        inv = -np.ones(len(rows), np.int64); inv[keep] = np.arange(n)
        self.prev = np.where(prev >= 0, inv[np.maximum(prev, 0)], -1)
        self.scr = np.asarray(self.S[self.sidx]).astype(np.float32)
        self.acts = [canonical_action(r) for r in self.rows]
        self.afeat = np.stack([action_features(a) for a in self.acts])
        self.y = np.array([A2I[a["type"]] for a in self.acts])
        self.xy = np.array([a["xy"] if a["type"] in ("tap", "long_press") and a["xy"] is not None else [np.nan, np.nan] for a in self.acts], np.float32)
        self.split = np.array([r["split"] for r in self.rows])
        self.ep = np.array([r["episode_id"] for r in self.rows])
        self.val_part = np.array([r.get("val_part", "") for r in self.rows])
        self.near_train = np.array([r.get("near_train_hamming", -1) for r in self.rows])
        self.text = [r["step_instruction"].strip() for r in self.rows]
        self.train = np.where(self.split == "train")[0]
        self.val = np.where(self.split == "validation")[0]
        self.val_dev = np.where(self.val_part == "dev")[0]
        self.val_eval = np.where(self.val_part == "eval")[0]

    def nxt(self):
        return np.where(self.nidx[:, None] >= 0, np.asarray(self.S[np.maximum(self.nidx, 0)]).astype(np.float32), self.scr)

    def episode_folds(self, k=5, seed=0):
        """fold id per record; train episodes only (validation = -1). Whole episodes share a fold."""
        uniq = np.unique(self.ep[self.train])
        f = dict(zip(uniq, np.random.default_rng(seed).integers(0, k, len(uniq))))
        return np.array([f[e] if s == "train" else -1 for e, s in zip(self.ep, self.split)])


def episode_bootstrap(values, eps, n_boot=2000, seed=0):
    """mean and 95% CI of a per-record metric, resampling whole episodes."""
    values = np.asarray(values, float); u, inv = np.unique(eps, return_inverse=True)
    sums = np.bincount(inv, values, len(u)); cnt = np.bincount(inv, minlength=len(u))
    rng = np.random.default_rng(seed); b = rng.integers(0, len(u), (n_boot, len(u)))
    m = sums[b].sum(1) / cnt[b].sum(1)
    return float(values.mean()), float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=1, ensure_ascii=False))


# ---------------------------------------------------------------- frozen-feature probe
import torch.nn as nn
import torch.nn.functional as F

C = len(ACTION_TYPES)
RADIUS = 0.14  # a predicted tap counts as correct within this normalised distance of the source point


class Probe(nn.Module):
    def __init__(self, d):
        super().__init__()
        self.body = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 512), nn.GELU(), nn.Dropout(0.2))
        self.cls, self.pt = nn.Linear(512, C), nn.Linear(512, 2)

    def forward(self, x):
        h = self.body(x)
        return self.cls(h), torch.sigmoid(self.pt(h)), h


def train_probe(X, y, xy, idx, seed, epochs=40):
    """X,y,xy: torch tensors on DEV (full table); idx: numpy indices used for training."""
    torch.manual_seed(seed)
    m = Probe(X.shape[1]).to(DEV); opt = torch.optim.AdamW(m.parameters(), 1e-3, weight_decay=0.05)
    it = torch.from_numpy(np.asarray(idx)).to(DEV); n = len(it)
    for _ in range(epochs * max(1, n // 256)):
        b = it[torch.randint(0, n, (min(256, n),), device=DEV)]
        lo, p, _ = m(X[b]); loss = F.cross_entropy(lo, y[b]); has = ~torch.isnan(xy[b, 0])
        if has.any():
            loss = loss + 2 * F.l1_loss(p[has], xy[b][has])
        opt.zero_grad(); loss.backward(); opt.step()
    return m.eval()


@torch.no_grad()
def probe_correct(m, X, y, xy, idx):
    """per-record (type_correct, step_correct) on idx; step = type correct and, for pointer actions, point within RADIUS."""
    it = torch.from_numpy(np.asarray(idx)).to(DEV)
    lo = torch.cat([m(X[it[i:i + 8192]])[0] for i in range(0, len(it), 8192)]); p = torch.cat([m(X[it[i:i + 8192]])[1] for i in range(0, len(it), 8192)])
    t = lo.argmax(1) == y[it]; has = ~torch.isnan(xy[it, 0])
    d = torch.linalg.norm(p - torch.nan_to_num(xy[it]), dim=1)
    s = t & (~has | (d <= RADIUS))
    loss = F.cross_entropy(lo, y[it], reduction="none")
    return t.float().cpu().numpy(), s.float().cpu().numpy(), loss.cpu().numpy()
