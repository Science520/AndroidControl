"""Optional per-item dose schedules. Eight passes, identical targets at all doses."""
from collections import Counter
import csv
import random
from schedule import HERE, SEEDS, digest, load

DOSES = (0,25,50,75,100)


def make_doses(strata, seed):
    rng = random.Random(seed)
    ranks, phases = {}, {}
    for i in sorted(strata):
        ranks[i] = rng.sample(range(4),4)
        phases[i] = [rng.randrange(2) for _ in range(4)]
    plans = {c:[] for c in DOSES}
    for epoch in range(8):
        order = sorted(strata)
        rng.shuffle(order)
        for i in order:
            o = phases[i][epoch//2] ^ (epoch%2)
            for j,c in enumerate(DOSES):
                matched = ranks[i][epoch//2] < j
                h = o ^ (not matched) if strata[i][0] else 0
                plans[c].append([i,"ak"[h]+"ak"[o]])
    return plans


def audit(strata, seed):
    plans = make_doses(strata, seed)
    assert all(len(p)==len(strata)*8 for p in plans.values())
    for rows in zip(*plans.values(), strict=True):
        assert len({(i,k[1]) for i,k in rows}) == 1
        if strata[rows[0][0]][0]:
            same = [k[0]==k[1] for i,k in rows]
            assert same == sorted(same) and same[0] == 0 and same[-1] == 1
    result = []
    for j,c in enumerate(DOSES):
        item = Counter((i,k) for i,k in plans[c])
        for i,(length,_) in strata.items():
            counts = [item[i,k] for k in ("aa","ak","ka","kk")]
            assert counts == ([j,4-j,4-j,j] if length else [4,4,0,0])
        result.append(dict(seed=seed,c=c,exposures=len(plans[c]),updates=len(plans[c])//4,
                           aa=j,ak=4-j,ka=4-j,kk=j,sha256=digest(plans[c])))
    print(f"Seed {seed} verified nested coupling and per-item counts at {DOSES}",flush=True)
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    data = load()
    rows = [row for seed in SEEDS for row in audit(data,seed)]
    with (HERE / "doses.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"PASS {len(rows)} dry-run plans. No training.")
