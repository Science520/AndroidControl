"""Phase 5 — overcomplete pool supply and matched-budget feasibility (CPU; machine candidates only).

Target unit: one screenshot group with >= 2 intents x >= 2 expressions per intent.
Supply is counted from Stage-C candidates at three state tiers (identical bytes / + pixel-near-identical /
+ embedding-only). Intents = classes of equivalent source actions; expressions = distinct step-instruction strings.
NOTHING here is human-reviewed: counts are an upper bound on what review could admit.

Budget feasibility on the candidate 2x2 groups (first two intents, first two expressions each):
  quota = 2 instruction-action examples per screenshot per pass (image exposures equal by construction)
  tokens = exact Qwen tokenizer count of (step instruction) + (serialized source action); image tokens are
           identical within a group once a single canonical screenshot is used.
  selector families:  paraphrase-pair {A1,A2}|{B1,B2};  contrast-pair {Ai,Bj};  individual = any 2 of 4.
  checks: exact token equality between families at pool level (subset-sum DP) and per optimizer update
          (random batches of 4 groups = 8 examples).
"""
import collections
import json
import sys

import numpy as np

from lib import V2, Data, actions_equivalent

D = Data()
E = np.load(V2 / "C/edges.npz")
from transformers import AutoTokenizer  # noqa: E402
from engine.common import DEFAULT_MODEL  # noqa: E402

tok = AutoTokenizer.from_pretrained(str(DEFAULT_MODEL), local_files_only=True)
(V2 / "P").mkdir(exist_ok=True)
out = {"human_reviewed_groups": 0, "note": "all groups below are unverified machine candidates"}
same_state = np.isin(E["type"], [0, 1, 2, 3, 4])  # every same-state candidate type
G2x2 = {}
for tier_name, max_tier in (("identical_bytes", 0), ("identical_or_pixel_near_identical", 1), ("plus_embedding_only", 2)):
    parent = {}
    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    m = same_state & (E["tier"] <= max_tier)
    for i, j in zip(E["i"][m], E["j"][m]):
        parent[find(int(i))] = find(int(j))
    groups = collections.defaultdict(list)
    for x in list(parent):
        groups[find(x)].append(x)
    n2 = n22 = 0; sizes = []; g22 = []
    for members in groups.values():
        intents = []  # list of lists of record ids with equivalent actions
        for r in sorted(members):
            for cl in intents:
                if actions_equivalent(D.acts[cl[0]], D.acts[r]):
                    cl.append(r); break
            else:
                intents.append([r])
        expr = []
        for cl in intents:
            seen = {}
            for r in cl:
                seen.setdefault(D.text[r].lower(), r)
            expr.append(list(seen.values()))
        multi = [e for e in expr if len(e) >= 2]
        n2 += len(intents) >= 2
        if len(multi) >= 2:
            n22 += 1; g22.append(multi); sizes.append(len(members))
    out[tier_name] = {"state_groups_with_any_candidate": len(groups), "groups_with>=2_intents": int(n2), "groups_with>=2_intents_each>=2_expressions": int(n22),
                      "episodes_in_2x2_groups": int(len({D.ep[r] for g in g22 for e in g for r in e})), "median_records_per_2x2_group": float(np.median(sizes)) if sizes else 0}
    G2x2[tier_name] = g22

def ntok(r):
    return len(tok(D.text[r])["input_ids"]) + len(tok(json.dumps(D.rows[r]["action"], separators=(",", ":")))["input_ids"])

for tier_name, g22 in G2x2.items():
    if not g22:
        out[tier_name]["budget"] = "no 2x2 candidate groups: constraint conflict = zero supply"; continue
    quad = np.array([[ntok(e[0][0]), ntok(e[0][1]), ntok(e[1][0]), ntok(e[1][1])] for e in g22])  # A1 A2 B1 B2
    para = [np.array([q[0] + q[1], q[2] + q[3]]) for q in quad]
    cont = [np.array([q[0] + q[2], q[0] + q[3], q[1] + q[2], q[1] + q[3]]) for q in quad]
    indiv = [np.concatenate([p, c]) for p, c in zip(para, cont)]
    def reach(opts):
        s = {0}
        for o in opts:
            s = {a + int(b) for a in s for b in set(o.tolist())}
        return s
    res = {"groups": len(quad), "tokens_per_example_mean": float(quad.mean()), "tokens_per_example_min_max": [int(quad.min()), int(quad.max())],
           "per_image_exposures": "2 per group per pass for every family (equal by construction, requires one canonical screenshot per group)"}
    use = quad[:60] if len(quad) > 60 else quad  # pool-level DP on up to 60 groups keeps the state set small and exact
    rp, rc = reach(para[: len(use)]), reach(cont[: len(use)])
    common = rp & rc
    res["pool_level(first %d groups)" % len(use)] = {"paraphrase_only_distinct_totals": len(rp), "contrast_only_distinct_totals": len(rc), "common_exact_totals": len(common), "feasible_exact_token_match": bool(common)}
    rng = np.random.default_rng(0); ok = diff = nb = 0
    for _ in range(2000):
        if len(quad) < 4: break
        b = rng.choice(len(quad), 4, replace=False); nb += 1
        a_, c_ = reach([para[k] for k in b]), reach([cont[k] for k in b])
        ok += bool(a_ & c_)
        diff += len(reach([indiv[k] for k in b])) > 1
    res["per_update(batch=4 groups, 8 examples, 2000 random batches)"] = {"batches": nb, "paraphrase_vs_contrast_exact_token_match_rate": round(ok / nb, 4) if nb else None,
                                                                           "batches_with_more_than_one_achievable_token_total": round(diff / nb, 4) if nb else None}
    res["structural_identity"] = ("In a 2x2 group every 2-subset is either a paraphrase pair or a contrast pair, so 'pair-preserving' and 'individual' "
                                  "selection choose from the same 6 subsets. They can only differ (a) by relation type (paraphrase-only vs contrast-only vs mixed), "
                                  "(b) by which groups are selected under a group budget, or (c) with quota 2 from groups holding > 4 options.")
    res["groups_with_more_than_4_options"] = int(sum(sum(len(e) for e in g) > 4 for g in g22))
    out[tier_name]["budget"] = res
    with open(V2 / f"P/groups_{tier_name}.jsonl", "w") as f:
        for g in g22:
            f.write(json.dumps({"status": "machine_candidate_unverified", "intents": [[{"source_id": D.rows[r]["source_id"], "step_instruction": D.rows[r]["step_instruction"], "action": D.rows[r]["action"]} for r in e] for e in g]}, ensure_ascii=False) + "\n")
(V2 / "P/summary.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1)); print("POOL_DONE")
