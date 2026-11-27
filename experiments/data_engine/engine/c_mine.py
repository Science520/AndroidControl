"""Stage C — large-scale counterfactual / relational mining.

1. Blocked exact kNN over unique screenshots on GPU (fp16 matmul; ~1M x 1M feasible on one A100).
2. For records on near-identical states, emit typed relation edges:
     same_state_diff_intent   screens match, actions differ, instructions differ   -> contrastive counterfactual
     paraphrase               screens match, actions equivalent, wording differs   -> same intent, different wording
     conflict                 screens match, instructions ~identical, actions differ, different episodes -> multimodal/noise
     history_dependent        same, but within one episode -> instruction underspecified without action history
     same_intent_diff_state   instructions ~identical, screens differ, same action type -> transfer pair
3. Transplant counterfactuals: for same_state_diff_intent pairs on near-duplicate screens across episodes,
   emit synthetic records (screen_i, instruction_j, action_j) with a confidence score and full provenance.
   These are machine-mined hypotheses, never presented as human labels.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch

from engine.common import actions_equivalent, canonical_action, load_records, log, write_json

REL = ["same_state_diff_intent", "paraphrase", "conflict", "same_intent_diff_state", "history_dependent"]


@torch.no_grad()
def knn(X: np.ndarray, k: int, block: int = 16384, device="cuda"):
    Xt = torch.from_numpy(X).to(device, torch.float16)
    sims, idxs = [], []
    for s in range(0, len(Xt), block):
        sim = Xt[s:s + block] @ Xt.T
        v, i = sim.topk(min(k, len(Xt)), dim=1)
        sims.append(v.float().cpu()); idxs.append(i.cpu())
    return torch.cat(sims).numpy(), torch.cat(idxs).numpy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", nargs="+", required=True)
    ap.add_argument("--features", required=True)
    ap.add_argument("--align", default=None, help="Stage B output dir (optional, adds alignment confidences)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--k", type=int, default=32)
    ap.add_argument("--state-sim", type=float, default=0.97)
    ap.add_argument("--transplant-sim", type=float, default=0.985)
    ap.add_argument("--same-instr-sim", type=float, default=0.98)
    ap.add_argument("--max-per-screen", type=int, default=64)
    ap.add_argument("--max-transplants", type=int, default=500000)
    ap.add_argument("--splits", nargs="+", default=["train", "unassigned"], help="only mine records in these splits")
    a = ap.parse_args()
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    F_ = Path(a.features)
    rows = load_records(a.records)
    S = np.load(F_ / "screen_table.npy")
    sidx = np.load(F_ / "screen_idx.npy")
    instr = np.load(F_ / "instr.npy").astype(np.float32)
    step = np.load(F_ / "step_instr.npy").astype(np.float32)
    has_step = np.abs(step).sum(1) > 0
    instr = np.where(has_step[:, None], step, instr)  # intent = step instruction when available, else goal
    text_of = [((r.get("step_instruction") or r.get("instruction")) or "").strip().lower() for r in rows]
    rank = np.load(Path(a.align) / "align_rank.npy") if a.align else np.full(len(rows), np.nan, np.float32)
    acts = [canonical_action(r) for r in rows]
    ok = np.array([r.get("split") in a.splits and s >= 0 for r, s in zip(rows, sidx)])
    by_screen = defaultdict(list)
    rng = np.random.default_rng(0)
    for i in np.where(ok)[0]:
        by_screen[int(sidx[i])].append(int(i))
    for s, lst in by_screen.items():
        if len(lst) > a.max_per_screen:
            by_screen[s] = rng.choice(lst, a.max_per_screen, replace=False).tolist()
    log(f"{ok.sum()} minable records on {len(by_screen)} screens; kNN over {len(S)} screens")
    ssim, snn = knn(S, a.k, device=dev)

    edges = {"i": [], "j": [], "type": [], "screen_sim": [], "instr_sim": []}
    transplants = []

    def add(i, j, t, s_sim):
        edges["i"].append(i); edges["j"].append(j); edges["type"].append(REL.index(t))
        edges["screen_sim"].append(s_sim); edges["instr_sim"].append(float(instr[i] @ instr[j]))

    seen = set()
    for u, recs_u in by_screen.items():
        for s_sim, v in zip(ssim[u], snn[u]):
            v = int(v)
            if s_sim < a.state_sim or v not in by_screen or (v, u) in seen:
                continue
            seen.add((u, v))
            for i in recs_u:
                for j in by_screen[v]:
                    if (u == v and j <= i) or i == j:
                        continue
                    ri, rj = rows[i], rows[j]
                    same_ep = ri["episode_id"] == rj["episode_id"] and ri["dataset_id"] == rj["dataset_id"]
                    eq = actions_equivalent(acts[i], acts[j])
                    same_text = text_of[i] == text_of[j]
                    isim = float(instr[i] @ instr[j])
                    if eq and not same_text:
                        add(i, j, "paraphrase", float(s_sim))
                    elif not eq and (same_text or isim >= a.same_instr_sim):
                        # same instruction + same screen + different action: inside one episode this is a goal-level
                        # instruction that needs history to disambiguate; across episodes it is multimodality/noise.
                        add(i, j, "history_dependent" if same_ep else "conflict", float(s_sim))
                    elif not eq:
                        add(i, j, "same_state_diff_intent", float(s_sim))
                        if not same_ep and s_sim >= a.transplant_sim:
                            for src, dst in ((j, i), (i, j)):  # move src's (instruction, action) onto dst's screen
                                conf = float(s_sim) * (float(rank[src]) if not np.isnan(rank[src]) else 1.0)
                                transplants.append({
                                    **{k: rows[dst][k] for k in ("dataset_id", "screenshot", "app_id", "split", "accessibility_tree")},
                                    "source_id": f"cf:{rows[src]['source_id']}->{rows[dst]['source_id']}",
                                    "episode_id": f"cf:{rows[dst]['episode_id']}", "step_id": rows[dst]["step_id"],
                                    "instruction": rows[src].get("instruction"), "step_instruction": rows[src].get("step_instruction"),
                                    "action": rows[src]["action"], "next_screenshot": None,
                                    "source_hash": None, "license": rows[dst].get("license"),
                                    "provenance": {"annotation_channel": "machine_counterfactual_transplant", "human_approved": False,
                                                   "instruction_action_from": rows[src]["source_id"], "screen_from": rows[dst]["source_id"],
                                                   "screen_sim": float(s_sim), "confidence": conf}})
    # cross-state same-intent pairs via instruction kNN (bounded)
    mi = np.where(ok)[0]
    if len(mi) > 1:
        isim_v, inn = knn(instr[mi], min(a.k, len(mi)), device=dev)
        for r_, (vals, nbrs) in enumerate(zip(isim_v, inn)):
            i = int(mi[r_])
            for val, jj in zip(vals, nbrs):
                j = int(mi[jj])
                if j <= i or val < a.same_instr_sim:
                    continue
                s_sim = float(S[sidx[i]].astype(np.float32) @ S[sidx[j]].astype(np.float32))
                same_ep = rows[i]["episode_id"] == rows[j]["episode_id"] and rows[i]["dataset_id"] == rows[j]["dataset_id"]
                if not same_ep and s_sim < a.state_sim and acts[i]["type"] == acts[j]["type"]:
                    add(i, j, "same_intent_diff_state", s_sim)

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    np.savez(out / "edges.npz", **{k: np.array(v) for k, v in edges.items()})
    with open(out / "transplants.jsonl", "w") as f:
        for t in sorted(transplants, key=lambda t: -t["provenance"]["confidence"])[: a.max_transplants]:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    t = np.array(edges["type"], dtype=int)
    counts = {r: int((t == k).sum()) for k, r in enumerate(REL)}
    write_json(out / "summary.json", {"records_minable": int(ok.sum()), "screens": len(by_screen), "edges": counts,
                                      "transplants": len(transplants), "thresholds": vars(a) | {"records": None}})
    log(f"edges {counts}; transplants {len(transplants)}")


if __name__ == "__main__":
    main()
