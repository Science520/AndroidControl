"""Archive only audited aggregate results. Never launch or modify GPU jobs."""
import csv
import fcntl
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "private"
SAVE = PRIVATE / "publication"
NAMES = {"g": "GLM-4.1V-9B", "e": "Gemma 4 E4B", "t": "UI-TARS-1.5-7B"}
CELLS = "Q1 Q3 Q4 Q6 Q7 Q8 XT D".split()
METRICS = "I M Y extra filtered wait A".split()
GRID = [(arm, seed) for arm in ("parent", "H", "T", "I", "Z", "S")
        for seed in range(5116, 5122)]
COLUMNS = ["seed", "arm", "cell", "n", *METRICS]
REMOTE = "git@github.com:Science520/AndroidControl.git"


def check(ok, what):
    if not ok:
        raise ValueError(what)


def read(path):
    return json.loads(path.read_bytes())


def atomic(path, data):
    path.parent.mkdir(exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def log(*args):
    print(datetime.now(timezone.utc).isoformat(timespec="seconds"), *args, flush=True)


def aggregate(task, scores):
    check(len(scores) == 3200, "reply count")
    totals = {c: dict.fromkeys(METRICS, 0) for c in CELLS}
    for j, row in enumerate(scores):
        cell = CELLS[j % 8]
        check((row["i"], row["cell"], row["seed"], row["arm"]) ==
              (j // 8, cell, task["seed"], task["arm"]), "unexpected score order")
        for metric in METRICS:
            check(row[metric] in (0, 1), metric)
            totals[cell][metric] += int(row[metric])
    return [[task["seed"], task["arm"], c, 400, *totals[c].values()] for c in CELLS]


def snapshot(key, start):
    phase = f"fr{key}{start:02d}"
    folder = PRIVATE / (phase + "-1")
    if not (folder / "audit.json").exists():
        return None
    audit = read(folder / "audit.json")
    if not (audit["verified"] and audit["success"] and audit["receipts"] == 4):
        return None
    launch = read(folder / "launch.json")
    check(launch["phase"] == phase and len(launch["tasks"]) == 4, phase)
    out = io.StringIO()
    table = csv.writer(out, lineterminator="\n")
    table.writerow(COLUMNS)
    for gpu in range(4):
        job = f"acl9_{phase}_1_{gpu}"
        task = launch["tasks"][job]
        arm, seed = GRID[start + gpu]
        check((task["model"], task["arm"], task["seed"]) == (key, arm, seed), job)
        fit = read(folder / job / "fit.json")
        check(fit["n"] == 6000 and fit["r"] == (0 if arm == "parent" else 3200), job)
        if arm == "parent":
            table.writerow([seed, arm, "", 0, *([""] * len(METRICS))])
        else:
            path = folder / job / "scores"
            if not path.exists():
                return None
            table.writerows(aggregate(task, read(path)))
    return out.getvalue().encode()


def verify_final(key, batches):
    import pandas as pd
    from analysis9 import decide
    path = ROOT / f"family_{key}_counts.csv"
    counts = pd.read_csv(path)
    check(list(counts.columns) == COLUMNS and len(counts) == 240, path.name)
    expected = [r for data in batches for r in list(csv.reader(io.StringIO(data.decode())))[1:]
                if r[1] != "parent"]
    with path.open() as fp:
        check(sorted(list(csv.reader(fp))[1:]) == sorted(expected), "snapshot mismatch")
    verdict = decide(counts, key)
    if not read(ROOT / f"gate9_{key}_0.json")["development"]["agreement"]:
        verdict.pop("preservation")
    check(verdict == read(ROOT / f"family_{key}_decision.json"), "decision mismatch")
    return verdict


def estimate(z):
    return "$%+.2f$ $[%.2f,%.2f]$" % (z["pp"], z["lo"], z["hi"])


def render(results):
    hits = sum(v["dissociation"] for v in results.values())
    lines = [r"\paragraph{Completed comparisons.}",
             f"Studies meeting all three criteria account for {hits} of {len(results)} "
             "completed evaluations. Only complete six-seed studies enter this denominator. "
             "UI-TARS is a same-lineage check. Each study comprises 96,000 replies. "
             "Estimates below are percentage-point differences from Sham with paired "
             "95\\% intervals and Holm-adjusted two-sided $p$ values."]
    for k, result in results.items():
        decision = "meets" if result["dissociation"] else "does not meet"
        lines.append(r"\paragraph{" + NAMES[k] + "} This model " + decision +
                     " the joint criterion.")
        for a, label in zip(["A1", "A2", "A3"], ["Deletion on omission",
                                                 "Insertion on surplus", "Deletion on surplus"]):
            z = result["primary"][a]
            p = "<0.001" if z["holm"] < .001 else f"={z['holm']:.4f}"
            lines.append(f"{label} ({a}) gives {estimate(z)} ($p{p}$).")
        if "preservation" in result:
            lines.append("Descriptive agreement differences from Full on Q1 with unadjusted intervals follow.")
            for arm, name in zip("TIZS", ["Deletion", "Insertion", "Both", "Sham"]):
                lines.append(f"{name} gives {estimate(result['preservation'][arm])}.")
    return ("\n".join(lines) + "\n").encode()


def paper_copy(source, work):
    paper = ROOT / "paper"
    for name in ("*.tex", "*.bib", "*.bst", "*.sty", "diagnosis.pdf"):
        for p in paper.glob(name):
            shutil.copyfile(p, work / p.name)
    (work / "replication.tex").write_bytes(source)
    tex = ROOT.parent / "history_acl_v5/private/tex"
    with (SAVE / "build.log").open("wb") as fp:
        subprocess.run([tex / "tectonic", "--only-cached", "--keep-logs", "main.tex"],
                       cwd=work, env=dict(os.environ, XDG_CACHE_HOME=str(tex / "cache")),
                       stdout=fp, stderr=subprocess.STDOUT, check=True, timeout=180)
    logtext = (work / "main.log").read_text()
    check(not any(s in logtext for s in ("undefined references", "Overfull", "multiply defined")),
          "check build.log")
    pdf = (work / "main.pdf").read_bytes()
    check(pdf.startswith(b"%PDF-") and b"%%EOF" in pdf[-128:], "incomplete pdf")
    return pdf


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True, timeout=120).strip()


def guard(tip):
    check(git("branch", "--show-current") == "main", "branch changed")
    check(git("remote", "get-url", "--push", "--all", "origin") == REMOTE, "remote changed")
    check(git("rev-parse", "HEAD") == tip, "unexpected local commit")


def store(state):
    atomic(SAVE / "state.json", (json.dumps(state, indent=2) + "\n").encode())


def commit(state, title, files):
    if not files:
        return
    guard(state["tip"])
    for path, data in files.items():
        p = ROOT / path
        check(not p.is_symlink(), path)
        if p.exists() and p.read_bytes() != data:
            check(path in ("paper/replication.tex", "paper/main.pdf")
                  and not git("status", "--porcelain", "--", path), "local edits " + path)
        if not p.exists() or p.read_bytes() != data:
            atomic(p, data)
    git("add", "--", *files)
    if git("diff", "--cached", "--name-only", "--", *files):
        guard(state["tip"])
        git("commit", "--only", "-m", title, "--", *files)
        tip = git("rev-parse", "HEAD")
        check(git("rev-parse", "HEAD^") == state["tip"], "concurrent change")
        state["tip"] = tip
        log("Committed", tip, title)
    state["saved"] = sorted(set(state["saved"]) | set(files))
    store(state)


def push(state):
    if state["pushed"] != state["tip"]:
        guard(state["tip"])
        git("push", "origin", state["tip"] + ":refs/heads/main")
        state["pushed"] = state["tip"]
        store(state)
        log("Pushed", state["tip"])


def collect(state):
    results = {}
    for key, model in NAMES.items():
        files = {}
        paths = []
        for i in range(0, 36, 4):
            path = f"publication/batches/fr{key}{i:02d}.csv"
            paths.append(path)
            if path in state["saved"]:
                continue
            data = snapshot(key, i)
            if data is None:
                break
            files[path] = data
        complete = f"family_{key}_decision.json"
        count = f"family_{key}_counts.csv"
        ready = len(paths) == 9 and all(p in state["saved"] or p in files for p in paths)
        if ready and (ROOT / complete).is_file():
            if complete not in state["saved"]:
                batches = [files[p] if p in files else (ROOT / p).read_bytes() for p in paths]
                results[key] = verify_final(key, batches)
                for p in (complete, count):
                    files[p] = (ROOT / p).read_bytes()
                commit(state, f"Report {model} replication across all six seeds", files)
                continue
            results[key] = read(ROOT / complete)
        if files:
            phase = Path(list(files)[-1]).stem
            commit(state, f"Archive verified {model} batches through {phase}", files)
    last = "families9.json"
    if last not in state["saved"] and (ROOT / last).is_file():
        report = read(ROOT / last)
        check(set(report) == {"result", "utc", "cost"} and set(report["result"]) == set("sget"), last)
        for k, decision in report["result"].items():
            if decision in ("replicated", "criteria_unmet"):
                check(k in results and (decision == "replicated") == results[k]["dissociation"], k)
            else:
                check(decision in ("not_admitted", "budget_stop"), k)
        commit(state, "Record final v9 family outcomes and GPU accounting", {last: (ROOT / last).read_bytes()})
    return results


def update_paper(state, results):
    if not results or list(results) == state["paper"]:
        return
    guard(state["tip"])
    check(not git("status", "--porcelain", "--", "paper"), "paper has local edits")
    source = render(results)
    with tempfile.TemporaryDirectory(dir=SAVE) as tmp:
        pdf = paper_copy(source, Path(tmp))
    commit(state, "Update the ACL appendix with completed replication tests",
           {"paper/replication.tex": source, "paper/main.pdf": pdf})
    state["paper"] = list(results)
    store(state)


def sync_published_tip(state):
    """Allow already published work outside v9 without pushing others' commits."""
    head = git("rev-parse", "HEAD")
    if head == state["tip"]:
        return
    guard(head)
    check(state["pushed"] == state["tip"], "unpublished local archive")
    check(git("rev-parse", "origin/main") == head, "unpublished local work")
    git("merge-base", "--is-ancestor", state["tip"], head)
    check(not git("diff", "--name-only", state["tip"], head, "--", "."), "v9 changed")
    check(git("ls-remote", "origin", "refs/heads/main").split()[0] == head, "remote changed")
    guard(head)
    state["tip"] = state["pushed"] = head
    store(state)
    log("Following published main", head)


def run():
    statefile = SAVE / "state.json"
    if not statefile.exists():
        tip = git("rev-parse", "origin/main")
        guard(tip)
        store(dict(tip=tip, pushed=tip, saved=[], paper=[]))
    log("Started", os.getpid())
    while datetime.now(timezone.utc) < datetime(2026, 12, 31, tzinfo=timezone.utc):
        state = read(statefile)
        try:
            sync_published_tip(state)
            results = collect(state)
            push(state)  # Save counts even if the paper build fails.
            update_paper(state, results)
            push(state)
            if "families9.json" in state["saved"]:
                log("All final reports pushed")
                return
            exit_file = PRIVATE / "family/queue.exit"
            if exit_file.exists() and exit_file.read_text().strip() not in ("", "0"):
                log("Family queue stopped. Archived verified batches only.")
                return
        except Exception:
            traceback.print_exc()
            try:
                push(read(statefile))
            except Exception:
                traceback.print_exc()
        time.sleep(45)
    log("Reached the v9 cutoff")


if __name__ == "__main__":
    os.umask(0o077)
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    SAVE.mkdir(exist_ok=True)
    with (SAVE / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run()
