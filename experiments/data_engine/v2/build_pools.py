"""Phase 2 — strict train / validation / test pools + leakage audit (CPU only).

Rules (whole episodes only; official split definitions preserved):
  * split comes from the publisher splits.json; an episode is never reassigned.
  * excluded, with reason:  missing_fields (publisher record lacks actions/step instructions),
    structure (screens != actions+1 or steps != actions), empty_step_instruction, reserved_pilot
    (episodes used by the earlier annotation pilot), cross_split_exact_screenshot (TRAIN episodes that share a
    byte-identical screenshot with any validation/test/reserved episode; held-out episodes are kept intact).
  * test pool is written to splits/test_sealed/ and is not an input of any engine stage.
Near-duplicates (256-bit dHash, pixel-only) are measured and reported, and validation steps are flagged
`near_train` so results can also be reported on the strict subset; they are not silently dropped.
"""
import collections
import glob
import json
from pathlib import Path

import numpy as np

DE = Path(__file__).resolve().parents[1]
ACQ, OUT = DE / "v2/acquisition", DE / "v2/splits"
NEAR, SIMILAR = 2, 10  # Hamming thresholds on 256 bits


def hamming_min(A, B, chunk=512):
    """for each row of A: min Hamming distance to any row of B, and argmin"""
    mn = np.empty(len(A), np.int32); am = np.empty(len(A), np.int64)
    for s in range(0, len(A), chunk):
        d = np.bitwise_count(A[s:s + chunk, None, :] ^ B[None, :, :]).sum(-1)
        mn[s:s + chunk] = d.min(1); am[s:s + chunk] = d.argmin(1)
    return mn, am


def main():
    off = {str(e): k for k, v in json.loads((DE / "raw/android_control/splits.json").read_text()).items() for e in v}
    reserved = {e for eps in json.loads((DE.parent / "gui_factory/inventory/androidcontrol.json").read_text())["available_shards_episodes"].values() for e in eps}
    ep_meta = {}
    for f in sorted(glob.glob(str(ACQ / "*.episodes.jsonl"))):
        for line in open(f):
            e = json.loads(line); ep_meta[e["episode_id"]] = e
    assert len(ep_meta) == sum(1 for f in glob.glob(str(ACQ / "*.episodes.jsonl")) for _ in open(f)), "duplicate episode ids across shards"
    reason = {}
    for eid, e in ep_meta.items():
        if e["missing_fields"]:
            reason[eid] = "missing_fields:" + ",".join(e["missing_fields"])
        elif not (e["screens_eq_actions_plus_1"] and e["steps_eq_actions"]):
            reason[eid] = "structure"
        elif e["empty_step_instructions"]:
            reason[eid] = "empty_step_instruction"
        elif eid in reserved:
            reason[eid] = "reserved_pilot"
        elif eid not in off:
            reason[eid] = "not_in_official_splits"
    rows = collections.defaultdict(list)
    for f in sorted(glob.glob(str(DE / "data/android_control/android_control-*.jsonl"))):
        for line in open(f):
            r = json.loads(line)
            rows[r["episode_id"]].append(r)
    split = {e: off.get(e) for e in ep_meta}
    # exact cross-split screenshots
    sha_eps = collections.defaultdict(set)
    for e, rs in rows.items():
        if e in reason and reason[e] != "reserved_pilot":
            continue
        for r in rs:
            for k in ("screenshot", "next_screenshot"):
                if r[k]:
                    sha_eps[r[k]["sha256"]].add(e)
    grp = lambda e: "reserved" if e in reserved else split[e]
    exact = collections.Counter();
    for h, es in sha_eps.items():
        gs = {grp(e) for e in es}
        if len(gs) > 1:
            exact["|".join(sorted(gs))] += 1
            if "train" in gs:
                for e in es:
                    if grp(e) == "train" and e not in reason:
                        reason[e] = "cross_split_exact_screenshot"
    admitted = {e for e in ep_meta if e not in reason}
    pools = {s: sorted(e for e in admitted if split[e] == s) for s in ("train", "validation", "test")}
    # ---- near-duplicate audit (pixel dHash)
    z = np.load(OUT / "dhash.npz"); h_of = dict(zip(z["sha"].tolist(), z["bits"]))
    def screens(eps):
        return sorted({r[k]["sha256"] for e in eps for r in rows[e] for k in ("screenshot", "next_screenshot") if r[k]})
    S = {s: screens(pools[s]) for s in pools}
    H = {s: np.stack([h_of[x] for x in S[s]]) for s in pools}
    audit = {"thresholds_bits_of_256": {"near": NEAR, "similar": SIMILAR}, "exact_cross_split_screens_before_quarantine": dict(exact)}
    # verify exact leakage is zero after quarantine
    for a, b in (("train", "validation"), ("train", "test"), ("validation", "test")):
        audit[f"exact_shared_screens_after_quarantine:{a}|{b}"] = len(set(S[a]) & set(S[b]))
    near_train = {}
    for s in ("validation", "test"):
        mn, _ = hamming_min(H[s], H["train"])
        near_train[s] = dict(zip(S[s], mn.tolist()))
        audit[f"{s}_screens"] = len(S[s])
        audit[f"{s}_screens_min_hamming_to_train"] = {"==0": int((mn == 0).sum()), f"<={NEAR}": int((mn <= NEAR).sum()), f"<={SIMILAR}": int((mn <= SIMILAR).sum())}
    # near-duplicate clusters inside train (union-find at <= NEAR)
    n = len(H["train"]); parent = np.arange(n)
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    pairs = 0
    for s in range(0, n, 512):
        d = np.bitwise_count(H["train"][s:s + 512, None, :] ^ H["train"][None, :, :]).sum(-1)
        ii, jj = np.nonzero(d <= NEAR)
        for i, j in zip(ii + s, jj):
            if i < j:
                pairs += 1
                a, b = find(i), find(j)
                if a != b:
                    parent[a] = b
    roots = collections.Counter(find(i) for i in range(n))
    multi = [c for c in roots.values() if c > 1]
    audit["train_unique_screens"] = n
    audit["train_near_duplicate_clusters(size>1)"] = len(multi)
    audit["train_screens_in_near_duplicate_clusters"] = int(sum(multi))
    audit["train_largest_near_duplicate_cluster"] = int(max(multi)) if multi else 0
    np.save(OUT / "train_dhash_cluster.npy", np.array([find(i) for i in range(n)]))
    (OUT / "train_screen_keys.json").write_text(json.dumps(S["train"]))
    # byte-identical screenshots
    occ = collections.Counter()
    for s in ("train",):
        for e in pools[s]:
            for r in rows[e]:
                occ[r["screenshot"]["sha256"]] += 1
    audit["train_steps"] = int(sum(occ.values())); audit["train_step_screens_unique"] = len(occ)
    audit["train_duplicate_step_screens(steps beyond first use)"] = int(sum(c - 1 for c in occ.values()))
    # ---- write pools
    rng = np.random.default_rng(20261119)
    val_eps = list(pools["validation"]); perm = rng.permutation(len(val_eps))
    dev = {val_eps[i] for i in perm[: len(val_eps) // 2]}
    (OUT / "test_sealed").mkdir(exist_ok=True)
    counts = {}
    for s in pools:
        path = OUT / ("test_sealed/test.jsonl" if s == "test" else f"{s}.jsonl")
        k = 0
        with open(path, "w") as f:
            for e in pools[s]:
                for r in rows[e]:
                    r["split"] = s
                    if s == "validation":
                        r["val_part"] = "dev" if e in dev else "eval"
                        r["near_train_hamming"] = near_train[s][r["screenshot"]["sha256"]]
                    f.write(json.dumps(r, ensure_ascii=False) + "\n"); k += 1
        counts[s] = {"episodes": len(pools[s]), "steps": k}
    with open(OUT / "excluded_episodes.jsonl", "w") as f:
        for e, why in sorted(reason.items()):
            f.write(json.dumps({"episode_id": e, "official_split": off.get(e), "reason": why, "shard": ep_meta[e]["shard"], "n_actions": ep_meta[e]["n_actions"]}) + "\n")
    audit["pools"] = counts
    audit["excluded_by_reason"] = dict(collections.Counter(w.split(":")[0] + "/" + str(off.get(e)) for e, w in reason.items()))
    audit["validation_dev_episodes"] = len(dev); audit["validation_eval_episodes"] = len(val_eps) - len(dev)
    audit["episode_in_multiple_pools"] = 0 if not (set(pools["train"]) & set(pools["validation"]) or set(pools["train"]) & set(pools["test"]) or set(pools["validation"]) & set(pools["test"])) else "VIOLATION"
    audit["official_episodes"] = dict(collections.Counter(off.values())); audit["official_missing_from_release"] = dict(collections.Counter(off[e] for e in off if e not in ep_meta))
    at = collections.Counter(t for e in pools["train"] for t in ep_meta[e]["action_types"])
    audit["train_action_types"] = dict(at)
    (OUT / "leakage_audit.json").write_text(json.dumps(audit, indent=1))
    print(json.dumps(audit, indent=1)); print("POOLS_DONE")


if __name__ == "__main__":
    main()
