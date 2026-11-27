"""Stage C (v2) — relational CANDIDATE mining on train episodes only (step instructions, no goal fallback).

Every output row is a machine-generated, unverified candidate. Rules deliberately avoid two false equations:
  * visual similarity != semantic equivalence: each pair records its state tier
        identical        same screenshot bytes
        near_identical   embedding cosine >= state_sim AND pixel dHash Hamming <= 2
        embedding_only   embedding cosine >= state_sim only  (weakest; may be a different state of the same layout)
  * different source actions != different intents: a non-equivalent action pair is only called a
    different-intent candidate when the two step instructions are also clearly different (instr cosine below the
    median of random pairs). Similar instructions + different actions are conflicts/history cases; the rest is
    'ambiguous'.
Candidate types
  paraphrase               same state, equivalent action, different wording
  same_state_diff_intent   same state, non-equivalent action, clearly different instruction (flag same_episode)
  history_dependent        same state, non-equivalent action, same/near-same instruction, same episode
  instruction_conflict     same state, non-equivalent action, same/near-same instruction, different episodes
  ambiguous                same state, non-equivalent action, instruction similarity in between
  same_intent_diff_state   same/near-same instruction, different state, same action type, different episodes
  duplicate                same state, equivalent action, same wording (counted, not stored)
Transplant candidates = cross-episode same_state_diff_intent pairs on identical/near_identical states (both
directions). Their validity is checked separately (v2/transplant_check.py); nothing here is ground truth.
"""
import argparse
import json
from collections import defaultdict

import numpy as np
import torch

from lib import DEV, V2, Data, actions_equivalent, log, write_json

TYPES = ["paraphrase", "same_state_diff_intent", "history_dependent", "instruction_conflict", "ambiguous", "same_intent_diff_state"]
TIERS = ["identical", "near_identical", "embedding_only", "different_state"]


@torch.no_grad()
def knn(X, k, block=8192):
    Xt = torch.from_numpy(np.ascontiguousarray(X)).to(DEV, torch.float32)
    v, i = zip(*[(Xt[s:s + block] @ Xt.T).topk(min(k, len(Xt)), 1) for s in range(0, len(Xt), block)])
    return torch.cat(v).cpu().numpy(), torch.cat(i).cpu().numpy()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--limit-episodes", type=int, default=None); ap.add_argument("--k", type=int, default=32)
    ap.add_argument("--state-sim", type=float, default=0.97); ap.add_argument("--out", default=str(V2 / "C")); a = ap.parse_args()
    D = Data(a.limit_episodes); out = __import__("pathlib").Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tr = D.train; assert set(D.split[tr]) == {"train"}
    keys = json.loads((V2 / "A/screen_keys.json").read_text())
    z = np.load(V2 / "splits/dhash.npz"); h_of = dict(zip(z["sha"].tolist(), z["bits"]))
    us = np.unique(D.sidx[tr]); loc = {int(s): i for i, s in enumerate(us)}
    Su = np.asarray(D.S[us]).astype(np.float32); Hu = np.stack([h_of[keys[s]] for s in us])
    by = defaultdict(list)
    for i in tr:
        by[loc[int(D.sidx[i])]].append(int(i))
    # instruction-similarity thresholds from the data (mean-pooled LLM states have a high similarity floor)
    rng = np.random.default_rng(0); p, q = rng.choice(tr, 200000), rng.choice(tr, 200000)
    rs = (D.step[p] * D.step[q]).sum(1); lo, hi = float(np.quantile(rs, 0.5)), float(np.quantile(rs, 0.999))
    log(f"instr cosine of random pairs: median {lo:.3f}, 99.9th pct {hi:.3f}; {len(tr)} train records on {len(us)} screens")
    ssim, snn = knn(Su, a.k)
    E = {k: [] for k in ("i", "j", "type", "tier", "screen_sim", "instr_sim", "hamming", "same_ep")}
    counts = defaultdict(int)

    def add(i, j, t, tier, s, isim, ham, same_ep):
        for k, v in zip(E, (i, j, TYPES.index(t), TIERS.index(tier), s, isim, ham, same_ep)):
            E[k].append(v)
        counts[f"{t}/{tier}/{'same_ep' if same_ep else 'cross_ep'}"] += 1

    for u in range(len(us)):
        if u not in by:
            continue
        for s, v in zip(ssim[u], snn[u]):
            v = int(v)
            if s < a.state_sim or v < u or v not in by:
                continue
            ham = int(np.bitwise_count(Hu[u] ^ Hu[v]).sum())
            tier = "identical" if u == v else ("near_identical" if ham <= 2 else "embedding_only")
            for i in by[u]:
                for j in by[v]:
                    if u == v and j <= i:
                        continue
                    same_ep = bool(D.ep[i] == D.ep[j]); eq = actions_equivalent(D.acts[i], D.acts[j])
                    same_text = D.text[i].lower() == D.text[j].lower(); isim = float(D.step[i] @ D.step[j])
                    if eq:
                        if same_text:
                            counts[f"duplicate/{tier}/{'same_ep' if same_ep else 'cross_ep'}"] += 1
                        else:
                            add(i, j, "paraphrase", tier, float(s), isim, ham, same_ep)
                    elif same_text or isim >= hi:
                        add(i, j, "history_dependent" if same_ep else "instruction_conflict", tier, float(s), isim, ham, same_ep)
                    elif isim < lo:
                        add(i, j, "same_state_diff_intent", tier, float(s), isim, ham, same_ep)
                    else:
                        add(i, j, "ambiguous", tier, float(s), isim, ham, same_ep)
    isv, inn = knn(D.step[tr], 16)
    for r_, (vals, nb) in enumerate(zip(isv, inn)):
        i = int(tr[r_])
        for val, jj in zip(vals, nb):
            j = int(tr[jj])
            if j <= i or D.ep[i] == D.ep[j] or D.acts[i]["type"] != D.acts[j]["type"]:
                continue
            if not (val >= hi or D.text[i].lower() == D.text[j].lower()):
                continue
            s = float(D.scr[i] @ D.scr[j])
            if s < a.state_sim:
                add(i, j, "same_intent_diff_state", "different_state", s, float(val), -1, False)
    E = {k: np.array(v) for k, v in E.items()}
    np.savez(out / "edges.npz", **E, source_id=np.array([r["source_id"] for r in D.rows]))
    m = (E["type"] == TYPES.index("same_state_diff_intent")) & (E["same_ep"] == 0) & (E["tier"] <= 1)
    by_type = {t: int((E["type"] == k).sum()) for k, t in enumerate(TYPES)}
    recs = {t: int(len(np.unique(np.concatenate([E["i"][E["type"] == k], E["j"][E["type"] == k]])))) for k, t in enumerate(TYPES)}
    write_json(out / "summary.json", {
        "status_of_every_row": "machine_candidate_unverified", "train_records": len(tr), "train_screens": len(us),
        "thresholds": {"state_sim_cosine": a.state_sim, "dhash_near_bits": 2, "instr_cos_low(median random pair)": lo, "instr_cos_high(99.9th pct random pair)": hi, "k": a.k},
        "candidate_pairs_by_type": by_type, "records_touched_by_type": recs, "counts_by_type_tier_episode": dict(sorted(counts.items())),
        "transplant_candidate_pairs(cross-episode diff-intent on identical/near-identical state)": int(m.sum()),
        "transplant_candidate_records(2 directions)": int(2 * m.sum())})
    log(f"C done: {by_type}; transplant pairs {int(m.sum())}")


if __name__ == "__main__":
    main()
