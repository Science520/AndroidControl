"""Build the two replication tables from the frozen counts and decisions."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent
MODELS = {"g": "GLM-4.1V-9B", "e": "Gemma 4 E4B", "t": "UI-TARS-1.5-7B"}
ARMS = {"H": "Full", "T": "Deletion", "I": "Insertion", "Z": "Both", "S": "Sham"}
TESTS = [("A1", "T", "M", "omission"), ("A2", "I", "E", "surplus"),
         ("A3", "T", "E", "surplus")]


def read_counts(key):
    with (RUN / f"family_{key}_counts.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    expected = {(seed, arm, cell) for seed in range(5116, 5122) for arm in ARMS
                for cell in "Q1 Q3 Q4 Q6 Q7 Q8 XT D".split()}
    assert len(rows) == len(expected) and all(int(x["n"]) == 400 for x in rows)
    assert {(int(x["seed"]), x["arm"], x["cell"]) for x in rows} == expected
    return {(arm, tag): sum(int(r[metric]) for r in rows
                            if r["arm"] == arm and r["cell"] in cells)
            for arm in ARMS for tag, metric, cells in [
                ("M", "M", ("Q3", "Q4")), ("E", "extra", ("Q6", "Q7")),
                ("new", "extra", ("Q8",))]}


def main():
    results = json.loads((RUN / "families9.json").read_text())["result"]
    totals = {k: read_counts(k) for k in MODELS}
    effects = []
    for k, model in MODELS.items():
        if effects:
            effects.append(r"\midrule")
        verdict = json.loads((RUN / f"family_{k}_decision.json").read_text())
        assert verdict["dissociation"] == (results[k] == "replicated")
        for test, arm, tag, name in TESTS:
            z = verdict["primary"][test]
            assert abs((totals[k][arm, tag] - totals[k]["S", tag]) / 48 - z["pp"]) < 1e-8
            row = [model if test == "A1" else "", f"{test} {ARMS[arm]} on {name}",
                   "$%+.2f$" % z["pp"], "$[%.2f,%.2f]$" % (z["lo"], z["hi"]),
                   f"{z['holm']:.4f}".lstrip("0")]
            effects.append(" & ".join(row) + r"\\")
    counts = []
    for arm, label in ARMS.items():
        row = [str(totals[k][arm, tag]) for k in MODELS for tag in ("M", "E", "new")]
        counts.append(" & ".join([label] + row) + r"\\")
    for name, lines in [("model_effects", effects), ("model_counts", counts)]:
        macro = name.replace("_", "")
        (HERE / f"{name}.tex").write_text(
            rf"\newcommand{{\{macro}}}{{%" + "\n" + "\n".join(lines) + "\n}\n")


if __name__ == "__main__":
    main()
