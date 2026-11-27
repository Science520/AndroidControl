"""Phase 6 — does temporal history resolve same-state / same-instruction / different-action cases?

Frozen-feature probes compare  pi(a_t | s_t, instruction)  with  pi(a_t | s_{t-k:t}, a_{t-k:t-1}, instruction)
for k = 1,2,3 (previous screen embeddings + fixed action features; zero vector + absence flag at episode start).
Instruction settings: LL (step instruction), HL (episode goal).
(1) Independent evaluation: fit on all train episodes, evaluate on all 137 validation episodes (no tuning on them),
    3 seeds, episode bootstrap, paired difference vs no-history.
(2) Candidate analysis on TRAIN with episode-level cross-fitting (out-of-fold predictions): step accuracy with and
    without history on records inside Stage-C history_dependent candidates, instruction_conflict candidates and
    all other records; and, per candidate pair, whether both members are predicted correctly.
All pools contain complete source trajectories only (screens = actions + 1, verified in Phase 1).
"""
import argparse

import numpy as np
import torch

from lib import DEV, V2, Data, episode_bootstrap, log, probe_correct, train_probe, write_json


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--limit-episodes", type=int, default=None); ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--C", default=str(V2 / "C")); ap.add_argument("--out", default=str(V2 / "H")); a = ap.parse_args(); P = __import__("pathlib").Path
    D = Data(a.limit_episodes); out = P(a.out); out.mkdir(parents=True, exist_ok=True)
    y = torch.from_numpy(D.y).to(DEV); xy = torch.from_numpy(D.xy).to(DEV); n = len(D.rows)
    hist = []
    for k in range(3):
        p = D.prev[k]; has = (p >= 0)[:, None].astype(np.float32)
        hist.append(np.concatenate([D.scr[np.maximum(p, 0)] * has, D.afeat[np.maximum(p, 0)] * has, has], 1))

    def feats(mode, k):
        return torch.from_numpy(np.concatenate([D.scr, D.step if mode == "LL" else D.goal] + hist[:k], 1)).to(DEV)

    res, table = {}, {}
    for mode in ("LL", "HL"):
        for k in (0, 1, 2, 3):
            X = feats(mode, k); runs = [probe_correct(train_probe(X, y, xy, D.train, s, a.epochs), X, y, xy, D.val) for s in (13, 37, 73)]
            res[(mode, k)] = {"type": np.mean([r[0] for r in runs], 0), "step": np.mean([r[1] for r in runs], 0), "seed_sd_step": float(np.std([r[1].mean() for r in runs]))}
            row = {"type_acc": [round(v, 4) for v in episode_bootstrap(res[(mode, k)]["type"], D.ep[D.val])], "step_acc": [round(v, 4) for v in episode_bootstrap(res[(mode, k)]["step"], D.ep[D.val])],
                   "step_seed_sd": round(res[(mode, k)]["seed_sd_step"], 4)}
            first = D.prev[0][D.val] < 0
            row["step_acc_first_step"] = round(float(res[(mode, k)]["step"][first].mean()), 4); row["step_acc_later_steps"] = round(float(res[(mode, k)]["step"][~first].mean()), 4)
            if k:
                row["step_diff_vs_no_history"] = [round(v, 4) for v in episode_bootstrap(res[(mode, k)]["step"] - res[(mode, 0)]["step"], D.ep[D.val])]
                row["type_diff_vs_no_history"] = [round(v, 4) for v in episode_bootstrap(res[(mode, k)]["type"] - res[(mode, 0)]["type"], D.ep[D.val])]
            table[f"{mode}/k={k}"] = row; log(f"{mode} k={k}: step {row['step_acc']}")
    # ---- (2) cross-fitted train predictions on candidate subsets
    fold = D.episode_folds(); cand = {}
    E = {k: v for k, v in np.load(P(a.C) / "edges.npz").items()}  # materialise: NpzFile re-reads on every access
    oof = {}
    for mode in ("LL", "HL"):
        for k in (0, 3):
            X = feats(mode, k); st = np.zeros(n, np.float32)
            for f in range(5):
                tr_, te_ = D.train[fold[D.train] != f], D.train[fold[D.train] == f]
                st[te_] = probe_correct(train_probe(X, y, xy, tr_, f, a.epochs), X, y, xy, te_)[1]
            oof[(mode, k)] = st
        log(f"OOF {mode} done")
    groups = {"history_dependent_candidates": E["type"] == 2, "instruction_conflict_candidates": E["type"] == 3}
    in_any = np.zeros(n, bool)
    for name, m in groups.items():
        i, j = E["i"][m], E["j"][m]; recs = np.unique(np.concatenate([i, j])); in_any[recs] = True
        d = {"pairs": int(m.sum()), "records": int(len(recs)), "episodes": int(len(set(D.ep[recs])))}
        for mode in ("LL", "HL"):
            for k in (0, 3):
                s = oof[(mode, k)]
                d[f"{mode}/k={k}"] = {"record_step_acc": [round(v, 4) for v in episode_bootstrap(s[recs], D.ep[recs])] if len(recs) else None,
                                      "pairs_both_correct": round(float((s[i] * s[j]).mean()), 4) if len(i) else None}
            if len(recs):
                d[f"{mode}/gain_k3_minus_k0"] = [round(v, 4) for v in episode_bootstrap(oof[(mode, 3)][recs] - oof[(mode, 0)][recs], D.ep[recs])]
                s0, s3 = oof[(mode, 0)], oof[(mode, 3)]
                d[f"{mode}/pairs_resolved_only_with_history"] = int(((s3[i] * s3[j] == 1) & (s0[i] * s0[j] == 0)).sum())
                d[f"{mode}/pairs_unresolved_with_history"] = int((s3[i] * s3[j] == 0).sum())
        cand[name] = d
    rest = D.train[~in_any[D.train]]
    cand["all_other_train_records"] = {"records": int(len(rest)), **{f"{mode}/k={k}": round(float(oof[(mode, k)][rest].mean()), 4) for mode in ("LL", "HL") for k in (0, 3)},
                                       **{f"{mode}/gain_k3_minus_k0": [round(v, 4) for v in episode_bootstrap(oof[(mode, 3)][rest] - oof[(mode, 0)][rest], D.ep[rest])] for mode in ("LL", "HL")}}
    np.savez(out / "oof_step_correct.npz", **{f"{m}_k{k}": v for (m, k), v in oof.items()})
    write_json(out / "summary.json", {"validation_records": len(D.val), "validation_episodes": len(set(D.ep[D.val])), "train_records": len(D.train),
                                      "format": "[mean, CI95 low, CI95 high], episode bootstrap of seed-averaged per-record score", "independent_validation": table, "train_oof_candidate_analysis": cand})
    log("H done")


if __name__ == "__main__":
    main()
