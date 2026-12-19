"""CPU design check only. make_plans returns two lists of [item_index, key_pair].
It never writes training IDs, prompt tokens, labels or model weights.
"""
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
V4 = HERE.parent / "history_acl_v4"
SEEDS = range(5101, 5111)
ARMS = ("fixed", "all_four")
JOINT = Counter(["aa", "ak", "ka", "kk"])


def digest(obj):
    return hashlib.sha256(json.dumps(obj, separators=(",",":")).encode()).hexdigest()


def load():
    def read(path, expected):
        buf = path.read_bytes()
        assert hashlib.sha256(buf).hexdigest() == expected
        return buf
    lock = json.loads((V4 / "EVAL_LOCK.json").read_bytes())["hashes"]
    data = HERE.parent / "lora/data"
    filename = "train_subset.jsonl"
    sha = json.loads((data / "manifest.json").read_bytes())["files"][filename]["sha256"]
    rows = [json.loads(s) for s in read(data/filename, sha).splitlines()]
    plans = json.loads(read(V4 / "private/4101.plans", lock["private/4101.plans"]))
    ids = sorted({i for i, _ in plans["50"]})
    assert len(ids) == 3999 and len(rows) == 4000
    assert all(Counter(i for i,_ in p) == Counter(ids*2) for p in plans.values())
    strata = {i:(len(rows[i]["history"]), rows[i]["target"]["action"]) for i in ids}
    print(f"Checked training membership for {len(strata)} items", flush=True)
    tokens = json.loads(read(V4 / "private/training", lock["private/training"]))
    assert [i for i,r in enumerate(tokens) if r is not None] == ids
    for i in ids:
        for o in "ak":
            x, y = tokens[i]["entries"]["a"+o]
            u, v = tokens[i]["entries"]["k"+o]
            assert y == v and len(x) == len(u)
            assert sum(a != b for a,b in zip(x,u)) == strata[i][0]
    print("Verified 3B answer token identity and equal prompt lengths under historical renaming", flush=True)
    return strata


def make_plans(strata, seed):
    rng = random.Random(seed)
    groups = defaultdict(list)
    singles, blocks, partner = [], [], {}
    for i in sorted(strata):
        if strata[i][0]:
            groups[strata[i]].append(i)
        else:
            singles.append(i)
    # Pair only within strata. The odd item in each stratum receives all four
    # combinations in both arms. Empty logs have no operative history key.
    for group in groups.values():
        rng.shuffle(group)
        if len(group)%2:
            singles.append(group.pop())
        for a,b in zip(group[::2], group[1::2], strict=True):
            blocks.append((a,b))
            partner[a] = b
            partner[b] = a
    plans = {arm:[] for arm in ARMS}
    assignment = {}
    for block in blocks+[(i,) for i in singles]:
        o0, o2, first = [rng.randrange(2) for _ in range(3)]
        for offset,i in enumerate(block):
            assignment[i] = ((o0,1-o0,o2,1-o2),first^offset)
    for epoch in range(4):
        # Interleave filler pairs to keep each randomized pair within a
        # four-example optimizer step, including across epoch boundaries.
        filler = singles.copy()
        rng.shuffle(filler)
        start, end = [], []
        if len(plans["fixed"])%2:
            start.append(filler.pop())
        if len(filler)%2:
            end.append(filler.pop())
        units = blocks + list(zip(filler[::2], filler[1::2], strict=True))
        rng.shuffle(units)
        ids = start + [i for unit in units for i in unit] + end
        assert sorted(ids) == sorted(strata)
        for i in ids:
            sequence, first = assignment[i]
            o = sequence[epoch]
            for arm in ARMS:
                swap = (epoch >= 2 and (arm=="all_four" or i not in partner))
                h = o ^ first ^ int(swap) if strata[i][0] else 0
                plans[arm].append([i,"ak"[h]+"ak"[o]])
    return plans, partner


def audit(strata, seed):
    plans, partner = make_plans(strata, seed)
    n = len(strata)
    a,b = map(plans.get, ARMS)
    assert len(a) == len(b) == 4*n and a[:2*n] == b[:2*n]
    assert all(i == j and u[1] == v[1] for (i,u),(j,v) in zip(a,b,strict=True))
    changed = sum(u != v for u,v in zip(a,b))
    assert changed == 2*len(partner)
    for t in range(0,len(a),4):
        def counts(p):
            return Counter((strata[i],k) for i,k in p[t:t+4])
        assert counts(a) == counts(b)
        batch = {i for i,k in a[t:t+4]}
        assert all(partner[i] in batch for i in batch if i in partner)
    for name, plan in plans.items():
        item = defaultdict(list)
        for i,k in plan:
            item[i].append(k)
        for i, history in item.items():
            assert Counter(k[1] for k in history) == Counter("aakk")
            if not strata[i][0]:
                continue
            assert Counter(k[0] for k in history) == Counter("aakk")
            if i not in partner or name == "all_four":
                assert Counter(history) == JOINT
            else:
                assert sorted(Counter(history).values()) == [2,2]
                assert len({k[0]==k[1] for k in history}) == 1
        assert Counter(k for i,k in plan if strata[i][0]) == Counter({k:3235 for k in JOINT})
    empty = sum(v[0]==0 for v in strata.values())
    return dict(seed=seed,items=n,paired_items=len(partner),empty=empty,
                nonempty_unpaired=n-empty-len(partner),exposures_per_arm=len(a),steps_per_arm=n,
                changed_exposures=changed, fixed_sha256=digest(a),all_four_sha256=digest(b))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    data = load()
    rows = []
    for seed in SEEDS:
        row = audit(data,seed)
        print(f"Seed {seed} verified {row['steps_per_arm']} update histograms, "
              f"{row['paired_items']} paired items, {row['changed_exposures']} changes",flush=True)
        rows.append(row)
    with (HERE / "schedule.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"PASS {len(rows)} schedule pairs. CPU dry run only, no training.")
