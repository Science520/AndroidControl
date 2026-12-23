"""Rebuild archived v9 aggregate tables without training or using any GPUs."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

import pandas as pd

V = Path("experiments/data_engine/research_reassessment_2027/history_acl_v9")
PUBLIC = Path(__file__).resolve().parents[1] / V
sys.path.insert(0, str(PUBLIC))
import analysis9
import bootstrap9


def verify_scores(private, tmp):
    analysis9.Q = bootstrap9.Q = private
    analysis9.W = bootstrap9.W = tmp
    counts = analysis9.collect("b")
    if counts.n.sum() != 283648:
        raise ValueError("Incomplete Qwen set")
    bootstrap9.supplemental()
    for name in ["counts9_b.csv", "shown9.csv", "crossed9.csv", "capability9.csv"]:
        left = pd.read_csv(PUBLIC / name)
        right = pd.read_csv(tmp / name)
        pd.testing.assert_frame_equal(left, right, atol=1e-10, rtol=1e-10)
        print("Matched", name)
    if analysis9.read(tmp / "decision9.json") != analysis9.read(PUBLIC / "decision9.json"):
        raise ValueError("Decision mismatch")
    print("Rebuilt 283,648 predictions from scored records")


def main():
    if not __debug__:
        raise SystemExit("Use Python without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", type=Path, help="Root containing restored v9 scores")
    args = parser.parse_args()
    for name, decision, key in [("counts9_b.csv", "decision9.json", "b")] + [
        (f"family_{k}_counts.csv", f"family_{k}_decision.json", k)
        for k in "get" if (PUBLIC / f"family_{k}_decision.json").is_file()
    ]:
        result = analysis9.decide(pd.read_csv(PUBLIC / name), key)
        if key != "b" and not analysis9.read(PUBLIC / f"gate9_{key}_0.json")["development"]["agreement"]:
            result.pop("preservation")
        if result != json.loads((PUBLIC / decision).read_text()):
            raise ValueError(f"Decision mismatch in {decision}. Check environment versions.")
        print("Matched", decision, {k: round(v["pp"], 4) for k, v in result["primary"].items()})
    if args.scores:
        with tempfile.TemporaryDirectory() as tmp:
            verify_scores(args.scores / V / "private", Path(tmp))


if __name__ == "__main__":
    main()
