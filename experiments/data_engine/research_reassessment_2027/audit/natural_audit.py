"""Natural-relationship audit of AndroidControl TRAIN (+ validation for one independent check). CPU only.

No test data is read. Nothing here is human-verified; every count is a machine count over publisher data.
Run:  CUDA_VISIBLE_DEVICES="" python natural_audit.py
Parts
 1  repeated states: exact bytes / pixel-near (dHash cluster, <=2 of 256 bits) groups, cross-episode, with what on them
 2  instructions: repeats, strict natural paraphrase / contrast / history pairs (no embedding similarity used)
 3  information ladder: which input first makes the frozen-feature probe get the step right
       screen only -> + episode goal -> + 3 steps of history -> step instruction
    (episode-cross-fitted on train; an extra seed measures how much of each cell is seed noise)
 4  what out-of-fold alignment predicts, against trivial baselines
 5  same goal text in several episodes: do the action sequences agree?
"""
import collections
import json
import re
import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "v2"))
import os
from lib import DEV, V2, Data, actions_equivalent, episode_bootstrap, probe_correct, train_probe  # noqa: E402

STAGE = sys.argv[1]; LIM = int(os.environ.get("LIMIT", 0)) or None; EPOCHS = int(os.environ.get("EPOCHS", 40)); TAG = "_smoke" if LIM else ""
assert STAGE in ("counts", "probes"); assert STAGE == "counts" or LIM or os.environ.get("GUI_GPU_LEASE"), "probes need a v3 GPU lease"
torch.set_num_threads(4)
D = Data(LIM); n = len(D.rows); tr = D.train; out = {"scope": "AndroidControl train pool only unless a key says validation; test never read",
                                                  "train_records": int(len(tr)), "train_episodes": int(len(set(D.ep[tr])))}
norm = lambda s: re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", s.lower())).strip()
step_n = [norm(t) for t in D.text]; goal_n = [norm(r["instruction"]) for r in D.rows]
sha = [r["screenshot"]["sha256"] for r in D.rows]

# ---------------------------------------------------------------- 1 repeated states
keys = json.load(open(V2 / "splits/train_screen_keys.json")); clus = np.load(V2 / "splits/train_dhash_cluster.npy")
assert len(keys) == len(clus); sha2c = dict(zip(keys, clus.tolist()))
if STAGE != "counts": sha2c = collections.defaultdict(int, sha2c)


def n_action_classes(members):
    cl = []
    for r in members:
        for c in cl:
            if actions_equivalent(D.acts[c[0]], D.acts[r]):
                c.append(r); break
        else:
            cl.append([r])
    return cl


def state_stats(group_of):
    g = collections.defaultdict(list)
    for i in tr:
        g[group_of(i)].append(int(i))
    multi = [m for m in g.values() if len(m) > 1]; cross = [m for m in multi if len({D.ep[i] for i in m}) > 1]
    s = {"state_groups_total": len(g), "groups_with>=2_steps": len(multi), "steps_in_those": sum(map(len, multi)),
         "groups_spanning>=2_episodes": len(cross), "steps_in_those_cross_episode_groups": sum(map(len, cross)), "episodes_in_those": len({D.ep[i] for m in cross for i in m})}
    di = da = both = contrast_pairs = para_pairs = 0; ex = []
    for m in cross:
        ins = {step_n[i] for i in m}; cl = n_action_classes(m)
        di += len(ins) > 1; da += len(cl) > 1
        cp = pp = 0
        for a in range(len(m)):
            for b in range(a + 1, len(m)):
                i, j = m[a], m[b]
                if D.ep[i] == D.ep[j] or step_n[i] == step_n[j]:
                    continue
                if actions_equivalent(D.acts[i], D.acts[j]): pp += 1
                else: cp += 1
        contrast_pairs += cp; para_pairs += pp; both += cp > 0
        if cp and len(ex) < 6:
            ex.append([{"source_id": D.rows[i]["source_id"], "step_instruction": D.text[i], "action": D.rows[i]["action"]} for i in m[:4]])
    s.update({"cross_episode_groups_with>=2_distinct_step_instructions": di, "cross_episode_groups_with>=2_non_equivalent_actions": da,
              "cross_episode_groups_with_a_different_instruction_AND_different_action_pair": both,
              "cross_episode_pairs:different_instruction+non_equivalent_action": contrast_pairs, "cross_episode_pairs:different_instruction+equivalent_action": para_pairs, "examples": ex})
    hist = rev = 0
    for m in multi:
        for a in range(len(m)):
            for b in range(a + 1, len(m)):
                i, j = m[a], m[b]
                if D.ep[i] != D.ep[j] or actions_equivalent(D.acts[i], D.acts[j]):
                    continue
                if step_n[i] == step_n[j]: hist += 1
                else: rev += 1
    s["same_episode_pairs:same_state+same_step_instruction+non_equivalent_action"] = hist
    s["same_episode_pairs:same_state+different_step_instruction+non_equivalent_action"] = rev
    return s


if STAGE == "counts": out["1_repeated_states"] = {"exact_bytes": state_stats(lambda i: sha[i]), "pixel_near_identical(dHash cluster)": state_stats(lambda i: sha2c[sha[i]]),
                            "note": "dHash clusters are single-linkage at <=2/256 bits, so a cluster can chain; 'same layout, different content' and 'same app, different screen' are NOT counted as the same state here"}


# ---------------------------------------------------------------- 2 instructions
ep_of_step = collections.defaultdict(set)
for i in tr: ep_of_step[step_n[i]].add(D.ep[i])
rep = {k: v for k, v in ep_of_step.items() if len(v) > 1}
ep_goal = {}
for i in tr: ep_goal.setdefault(D.ep[i], goal_n[i])
by_goal = collections.defaultdict(list)
for e, g in ep_goal.items(): by_goal[g].append(e)
out["2_instructions"] = {"distinct_normalised_step_instructions": len(ep_of_step), "step_instructions_used_in>=2_episodes": len(rep),
                         "steps_whose_instruction_recurs_in_another_episode": int(sum(step_n[i] in rep for i in tr)),
                         "most_repeated": sorted(((len(v), k) for k, v in rep.items()), reverse=True)[:15],
                         "distinct_normalised_goals": len(by_goal), "goals_used_by>=2_episodes": int(sum(len(v) > 1 for v in by_goal.values())),
                         "episodes_sharing_a_goal_text": int(sum(len(v) for v in by_goal.values() if len(v) > 1)),
                         "median_words_step_instruction": float(np.median([len(step_n[i].split()) for i in tr])), "median_words_goal": float(np.median([len(g.split()) for g in ep_goal.values()]))}
print(json.dumps(out["2_instructions"], indent=1)[:1500], flush=True)

# ---------------------------------------------------------------- 5 same goal, several episodes
seq = collections.defaultdict(list)
for i in tr: seq[D.ep[i]].append(i)
same = diff_len = diff_types = same_types_diff_targets = 0
for g, eps in by_goal.items():
    for a in range(len(eps)):
        for b in range(a + 1, len(eps)):
            A, B = seq[eps[a]], seq[eps[b]]
            if len(A) != len(B): diff_len += 1
            elif [D.acts[i]["type"] for i in A] != [D.acts[i]["type"] for i in B]: diff_types += 1
            elif all(actions_equivalent(D.acts[i], D.acts[j]) for i, j in zip(A, B)): same += 1
            else: same_types_diff_targets += 1
out["5_same_goal_episode_pairs"] = {"pairs": same + diff_len + diff_types + same_types_diff_targets, "equivalent_action_sequence": same, "different_length": diff_len,
                                    "same_length_different_action_types": diff_types, "same_types_different_targets_or_text": same_types_diff_targets,
                                    "note": "different coordinates on different screens are not evidence of different intent; this only sizes the supply"}
if STAGE == "counts":
    (HERE / f"natural_counts{TAG}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False)); print("COUNTS_DONE"); sys.exit(0)

# ---------------------------------------------------------------- 3 information ladder
y = torch.from_numpy(D.y).to(DEV); xy = torch.from_numpy(D.xy).to(DEV); fold = D.episode_folds()
hist = []
for k in range(3):
    p = D.prev[k]; has = (p >= 0)[:, None].astype(np.float32)
    hist.append(np.concatenate([D.scr[np.maximum(p, 0)] * has, D.afeat[np.maximum(p, 0)] * has, has], 1))
FE = {"S": [D.scr], "S+G": [D.scr, D.goal], "S+G+H3": [D.scr, D.goal] + hist, "S+L": [D.scr, D.step], "S+H3": [D.scr] + hist}


def oof(name, seed_off=0, epochs=EPOCHS):
    X = torch.from_numpy(np.concatenate(FE[name], 1)).to(DEV); st = np.zeros(n, np.float32); ty = np.zeros(n, np.float32)
    for f in range(5):
        a, b = tr[fold[tr] != f], tr[fold[tr] == f]
        t_, s_, _ = probe_correct(train_probe(X, y, xy, a, f + seed_off, epochs), X, y, xy, b); st[b] = s_; ty[b] = t_
    print("oof", name, seed_off, round(float(st[tr].mean()), 4), flush=True)
    return st, ty


SO = int(os.environ.get("SEED_OFF", 0))
if SO:  # extra label seed: all five input sets cross-fitted again with a different probe seed; nothing else is recomputed
    c = {k: oof(k, SO)[0] for k in ("S", "S+G", "S+G+H3", "S+L", "S+H3")}
    np.savez(HERE / f"ladder_train_oof_seedoff{SO}{TAG}.npz", keep=D.keep, **{k.replace("+", "_"): v for k, v in c.items()}); print("SEED_LADDER_DONE"); sys.exit(0)
saved = {k: v[D.keep] for k, v in np.load(V2 / "H/oof_step_correct.npz").items()}
R = {"S": oof("S"), "S_seed2": oof("S", 100), "S+H3": oof("S+H3"), "S+G_seed2": oof("S+G", 100)}
c = {"S": R["S"][0], "S+G": saved["HL_k0"], "S+G+H3": saved["HL_k3"], "S+L": saved["LL_k0"], "S+H3": R["S+H3"][0]}
lad = {"step_acc_train_oof": {k: [round(v, 4) for v in episode_bootstrap(c[k][tr], D.ep[tr])] for k in c},
       "type_acc_train_oof": {"S": round(float(R["S"][1][tr].mean()), 4), "S+H3": round(float(R["S+H3"][1][tr].mean()), 4)},
       "seed_noise": {"S: share of records whose correctness flips between two seeds": round(float((R["S"][0][tr] != R["S_seed2"][0][tr]).mean()), 4),
                      "S+G: same": round(float((saved["HL_k0"][tr] != R["S+G_seed2"][0][tr]).mean()), 4)}}
first = np.select([c["S"] == 1, c["S+G"] == 1, c["S+G+H3"] == 1, c["S+L"] == 1], [0, 1, 2, 3], 4)
names = ["screen_alone", "needs_goal", "needs_history_given_goal", "needs_step_instruction", "unresolved_by_probe"]
lad["first_sufficient_input(share of train steps)"] = {names[k]: round(float((first[tr] == k).mean()), 4) for k in range(5)}
types = sorted(set(a["type"] for a in D.acts))
lad["by_action_type"] = {t: {"n": int(sum(D.acts[i]["type"] == t for i in tr)), **{names[k]: round(float(np.mean([first[i] == k for i in tr if D.acts[i]["type"] == t])), 3) for k in range(5)}} for t in types
                         if sum(D.acts[i]["type"] == t for i in tr) >= (100 if not LIM else 5)}
pos = np.array([r["step_id"] for r in D.rows])
lad["by_step_position"] = {str(p_) if p_ < 5 else "5+": {names[k]: round(float((first[tr][(pos[tr] == p_) if p_ < 5 else (pos[tr] >= 5)] == k).mean()), 3) for k in range(5)} for p_ in range(6)}
lad["instruction_gain_per_record"] = {"S+L correct and S wrong": round(float(((c["S+L"] == 1) & (c["S"] == 0))[tr].mean()), 4), "S correct and S+L wrong": round(float(((c["S+L"] == 0) & (c["S"] == 1))[tr].mean()), 4),
                                      "both correct": round(float(((c["S+L"] == 1) & (c["S"] == 1))[tr].mean()), 4), "both wrong": round(float(((c["S+L"] == 0) & (c["S"] == 0))[tr].mean()), 4)}
lad["history_gain_per_record(goal setting)"] = {"S+G+H3 correct and S+G wrong": round(float(((c["S+G+H3"] == 1) & (c["S+G"] == 0))[tr].mean()), 4), "S+G correct and S+G+H3 wrong": round(float(((c["S+G+H3"] == 0) & (c["S+G"] == 1))[tr].mean()), 4)}
# independent validation: train on all train, evaluate on 137 validation episodes, 3 seeds
val = {}
for name in ("S", "S+H3", "S+G", "S+G+H3", "S+L"):
    X = torch.from_numpy(np.concatenate(FE[name], 1)).to(DEV); runs = [probe_correct(train_probe(X, y, xy, tr, s, EPOCHS), X, y, xy, D.val) for s in (13, 37, 73)]
    val[name] = {"type_acc": [round(v, 4) for v in episode_bootstrap(np.mean([r[0] for r in runs], 0), D.ep[D.val])], "step_acc": [round(v, 4) for v in episode_bootstrap(np.mean([r[1] for r in runs], 0), D.ep[D.val])]}
    print("val", name, val[name], flush=True)
lad["validation_independent(137 episodes, 3 seeds, [mean, lo, hi])"] = val
out["3_information_ladder"] = lad
np.savez(HERE / f"ladder_train_oof{TAG}.npz", keep=D.keep, first=first, **{k.replace("+", "_"): v for k, v in c.items()})

# ---------------------------------------------------------------- 4 what alignment predicts
def auc(score, label):
    o = np.argsort(score); r = np.empty(len(o)); r[o] = np.arange(1, len(o) + 1); p = label.sum(); q = len(label) - p
    return float((r[label == 1].sum() - p * (p + 1) / 2) / (p * q))


al = np.load(V2 / "B/align_rank.npy")[D.keep]; scr_pos = np.load(V2 / "B/scores_screen.npz")["random255/pct_rank"][D.keep]
freq = np.bincount(D.y[tr], minlength=int(D.y.max()) + 1)[D.y] / len(tr); ln = np.array([len(s.split()) for s in step_n], float)
tgt = {"probe S+L step correct (train OOF)": c["S+L"][tr], "instruction needed: S wrong & S+L correct": ((c["S+L"] == 1) & (c["S"] == 0))[tr].astype(float)}
out["4_alignment_as_signal"] = {t: {"oof_alignment_rank": round(auc(al[tr], v), 3), "screen_only_alignment_rank": round(auc(scr_pos[tr], v), 3), "action_class_frequency": round(auc(freq[tr], v), 3),
                                    "step_instruction_length_words": round(auc(ln[tr], v), 3)} for t, v in tgt.items()}
out["4_alignment_as_signal"]["note"] = "AUC of each score for a probe-defined target. There are NO source quality labels in AndroidControl, so annotation quality cannot be validated without a human audit."
out["4_alignment_as_signal"]["alignment_rank_by_ladder_cell(mean)"] = {names[k]: round(float(al[tr][first[tr] == k].mean()), 3) for k in range(5)}
(HERE / f"natural_probes{TAG}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps({k: out[k] for k in ("3_information_ladder", "4_alignment_as_signal")}, indent=1)); print("AUDIT_DONE")
