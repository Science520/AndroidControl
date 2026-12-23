"""Offline test. No experiment writes, GPU work, SSH or network."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

import publish as p

sys.path.insert(0, str(p.ROOT))
from analysis9 import decide
import pandas as pd


def simulate(tmp):
    remote = tmp / "test.git"
    subprocess.run(["git", "init", "-q", "--bare", remote], check=True)
    base = tmp / "study"
    base.mkdir()
    data = pd.read_csv(p.ROOT / "counts9_b.csv")
    data = data[(data.seed <= 5121) & data.arm.isin(list("HTIZS")) &
                data.cell.isin(p.CELLS + ["Q5"])][p.COLUMNS].copy()
    data.loc[data.cell == "Q5", "cell"] = "D"  # Fixture only.
    private = base / "private"
    save = private / "publication"
    save.mkdir(parents=True)
    (base / "publication").mkdir()
    with patch.multiple(p, ROOT=base, SAVE=save, PRIVATE=private, REMOTE=str(remote)):
        p.git("init", "-q", "-b", "main")
        p.git("config", "user.name", "Test")
        p.git("config", "user.email", "test@example.invalid")
        p.git("remote", "add", "origin", str(remote))
        p.git("commit", "--allow-empty", "-m", "fixture")
        tip = p.git("rev-parse", "HEAD")
        state = dict(tip=tip, pushed=tip, paper=[], saved=[])
        (base / "unrelated").write_text("keep staged\n")
        p.git("add", "unrelated")
        assert not p.collect(state)
        for key in p.NAMES:
            gate = key == "t"
            (base / f"gate9_{key}_0.json").write_text(json.dumps({"development":{"agreement":gate}}))
            data.to_csv(base / f"family_{key}_counts.csv", index=False)
            result = decide(data, key)
            if not gate:
                del result["preservation"]
            (base / f"family_{key}_decision.json").write_text(json.dumps(result))
            for i in range(0, 36, 4):
                rows = pd.concat([data[(data.seed == s) & (data.arm == a)] for a,s in p.GRID[i:i+4]])
                path = f"publication/batches/fr{key}{i:02d}.csv"
                p.atomic(base/path, rows.to_csv(index=False).encode())
                state["saved"].append(path)
            results = p.collect(state)
            assert results[key] == result
            p.push(state)
            assert p.git("rev-parse", "origin/main") == state["tip"]
            assert p.git("diff", "--cached", "--name-only") == "unrelated"
            assert "unrelated" not in p.git("ls-tree", "-r", "HEAD")
            current = state["tip"]
            assert p.collect(state) == results and state["tip"] == current
        (base / "families9.json").write_text(json.dumps(dict(
            utc="fixture", cost={}, result=dict(s="not_admitted", **{
                k:"replicated" if v["dissociation"] else "criteria_unmet" for k,v in results.items()}))))
        p.collect(state)
        p.push(state)
        assert "families9.json" in state["saved"]
        assert p.git("rev-parse", "origin/main") == state["tip"]
        # Simulate an unrelated commit and a concurrent, unpublished edit.
        p.git("commit", "--allow-empty", "--only", "-m", "separate work")
        try:
            p.sync_published_tip(state)
        except ValueError:
            pass
        else:
            raise AssertionError("accepted unpublished commit")
        p.git("push", "origin", "main")
        p.sync_published_tip(state)
        assert state["tip"] == p.git("rev-parse", "HEAD")
        (base / "families9.json").write_text("{}")
        p.git("commit", "--only", "-m", "changed v9 output", "--", "families9.json")
        p.git("push", "origin", "main")
        try:
            p.sync_published_tip(state)
        except ValueError:
            pass
        else:
            raise AssertionError("accepted changed results")
        return results


if __name__ == "__main__":
    os.umask(0o077)
    task = dict(seed=5116, arm="H")
    rows = [dict(task, i=i, cell=c, **dict.fromkeys(p.METRICS, 0))
            for i in range(400) for c in p.CELLS]
    assert len(p.aggregate(task, rows)) == 8
    for bad in (rows[:-1], rows[::-1]):
        try:
            p.aggregate(task, bad)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid data accepted")
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        results = simulate(tmp)
        if "--build" in sys.argv:
            build = tmp / "build"
            build.mkdir()
            with patch.object(p, "SAVE", tmp):
                p.paper_copy(p.render(results), build)
    print("Offline publication checks passed")
