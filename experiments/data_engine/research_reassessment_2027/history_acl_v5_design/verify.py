"""Lightweight consistency checks of aggregate files. Uses only the standard library."""
import csv
from pathlib import Path
from math import isclose
import re

D = Path(__file__).resolve().parent
V = D.parent / "history_acl_v4"


def table(name, root=D):
    with (root / (name+".csv")).open() as f:
        return list(csv.DictReader(f))


def check(x, y):
    assert isclose(x, y, abs_tol=1e-9), (x, y)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    for file in ("README.md","PROMPT.md"):
        s = (D/file).read_text()
        assert "§" not in s and s.count("```")%2 == 0
        for target in re.findall(r"\]\(([^)]+)\)",s):
            if not target.startswith("https://"):
                assert (D/target).is_file(),target
    print("Local document links OK")
    results = {(r["sample"],r["measure"]):r for r in table("decomposition")}
    switches = table("switches")
    for code,n in (("Nb",562),("Np",562),("Eb",490)):
        rates = table(code+"_rates",V)
        for c in ("25","50","75"):
            cells = [r for r in rates if r["c"]==c and r["s"]=="-1" and r["cell"][0] in "HT"]
            assert len(cells)==8 and all(int(r["n"])==3*n for r in cells)
            # Balanced three-factor Walsh coefficient, with T and action positive.
            beta = sum((1 if r["cell"][0]=="T" else -1)*(1 if r["cell"][1]==r["cell"][2] else -1)
                       *100*int(r["M"])/int(r["n"]) for r in cells)/8
            check(beta*4,float(results[code,c+".K"]["pp"]))
            parts = [u for u in switches if u["sample"]==code and u["c"]==c]
            assert len(parts)==24
            for name,measure in [("flips","K"),("same_type","K_same_type"),("same_Y","K_same_to_Y"),
                                 ("same_W","K_same_to_W"),("absent","K_absent")]:
                for seed in ("4101","4102","4103"):
                    total = sum(int(r[name])*(1 if r["form"]=="T" else -1)
                                *(1 if r["missing_on"]=="match" else -1) for r in parts if r["seed"]==seed)
                    check(100*total/(2*n), float(results[code,c+"."+measure]["s"+seed]))
        print(f"{code} contrasts checked for all 3 doses and matched seeds")
    r = [u for u in switches if u["sample"]=="Nb" and u["c"]=="50" and u["form"]=="T"]
    assert [sum(int(u[k]) for u in r) for k in ["flips","same_type","absent"]]==[694,630,63]
    for result in table("wording_delta"):
        k,metric = result["measure"].split(".")
        def avg(code):
            rates = [r for r in table(code+"_rates",V) if r["c"]=="50" and r["s"]=="-1"
                     and (r["cell"][0]==k[0] if k.endswith("_avg") else r["cell"][:-1]==k)]
            return 100*sum(int(r[metric]) for r in rates)/sum(int(r["n"]) for r in rates)
        check(avg("Np")-avg("Nb"),float(result["pp"]))
    assert [int(r["min_pair_errors"]) for r in table("separability") if r["contrast"]=="order_action"]==[9,12,5]
    assert len(table("wording"))==18
    assert len(table("schedule"))==10 and len(table("doses"))==50
    print("PASS main flip counts, 65 wording deltas, order bounds, wording and schedule sizes")


if __name__ == "__main__":
    main()
