"""Planning scenarios for a fixed task panel. No cross-task or model-population inference."""
import csv
from math import sqrt
from pathlib import Path
from statistics import mean, stdev
from scipy.stats import nct, t

HERE = Path(__file__).resolve().parent
BASE = HERE.parent/"history_acl_v4"


def power(n, sd, effect):
    cutoff = t.ppf(.975,n-1)
    shift = sqrt(n)*effect/sd
    return nct.cdf(-cutoff,n-1,shift) + nct.sf(cutoff,n-1,shift)


def main():
    with (BASE/"Nb_effects.csv").open() as f:
        row, = [r for r in csv.DictReader(f) if r["endpoint"]=="M" and r["metric"]=="theta"]
    seeds = [float(row[f"s{i}"]) for i in range(3)]
    sd = stdev(seeds)
    print(f"Old theta, task panel fixed. Mean={mean(seeds):.3f} pp, seed SD={sd:.3f} pp")
    with (BASE/"costs.csv").open() as f:
        costs = [r for r in csv.DictReader(f) if r["phase"].startswith("fit")]
    assert len(costs)==9
    rate = mean(float(r["training_seconds"])/int(r["train"]) for r in costs)
    print(f"Old 3B training seconds/exposure={rate:.4f}. Excludes dev, inference, setup and idle time.")
    out=[]
    for scale in [3.,sd,6.]:
        for effect in [3.,5.]:
            first = next(n for n in range(3,201) if power(n,scale,effect)>=.8)
            for n in [3,5,8,10,12,16,24,32]:
                p = power(n,scale,effect)
                out.append(dict(seed_sd_pp=scale,target_pp=effect,matched_seeds=n,power=p,
                                first_n_at_80pct=first,training_hours_3B_2arms_4passes=2*n*15996*rate/3600))
                if n == 8:
                    print(f"SD={scale:.2f}, delta={effect:g}, power at 8={p:.3f}, n at 80%={first}")
    with (HERE/"seed_planning.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=out[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)
    print(f"Saved {len(out)} normal paired-difference scenarios. These do not estimate v5 variance.")


if __name__ == "__main__":
    main()
