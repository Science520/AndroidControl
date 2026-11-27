"""Build the masked-input LoRA data files (CPU). Train and validation pools only; the sealed test split is never opened.

  data/train_subset.jsonl      N_TRAIN random train steps (seeded), identical for every condition and seed
  data/eval_validation.jsonl   all 690 official validation steps
  data/eval_probe_labelled.jsonl  600 held-out TRAIN steps, 120 per probe sufficiency cell, at most one per episode;
                               their episodes are excluded from train_subset. Lets us compare VLM behaviour with the
                               frozen-feature labels (and later with the human audit, which samples from these steps).
Episodes of every Project 11/12 review candidate are excluded from train_subset as well.
Each row carries all three views of the same step: screenshot, goal, step instruction, previous <=3 actions.
"""
import collections, hashlib, json, pathlib, random
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parent; V2 = RR.parent / "v2"
N_TRAIN, SEED, PER_CELL = 4000, 20261125, 120
CELLS = ["screen_alone", "needs_goal", "needs_history_given_goal", "needs_step_instruction", "unresolved_by_probe"]
rows = [json.loads(l) for l in open(V2 / "A/records.jsonl")]
lad = np.load(RR / "audit/ladder_train_oof.npz"); assert (lad["keep"] == np.arange(len(rows))).all(); first = lad["first"]


def target(r):
    a = r["action"]; t = a["action_type"]; w, h = r["screenshot"]["width"], r["screenshot"]["height"]
    if t in ("click", "long_press"): return {"action": t, "x": round(a["x"] / w, 4), "y": round(a["y"] / h, 4)}
    if t == "scroll": return {"action": "scroll", "direction": a["direction"]}
    if t == "input_text": return {"action": "type", "text": a["text"]}
    if t == "open_app": return {"action": "open_app", "app_name": a["app_name"]}
    return {"action": {"navigate_back": "back", "navigate_home": "home", "wait": "wait"}[t]}


by_ep = collections.defaultdict(list)
for i, r in enumerate(rows): by_ep[(r["split"], r["episode_id"])].append(i)
for v in by_ep.values(): v.sort(key=lambda i: rows[i]["step_id"])


def make(i, extra=None):
    r = rows[i]; seq = by_ep[(r["split"], r["episode_id"])]; k = seq.index(i)
    # history uses only contiguous earlier steps of the same episode that are present in the pool
    hist = [target(rows[j]) for j in seq[max(0, k - 3):k] if rows[j]["step_id"] < r["step_id"]]
    d = {"source_id": r["source_id"], "episode_id": r["episode_id"], "step_id": r["step_id"], "split": r["split"], "screenshot": r["screenshot"]["path"], "screenshot_sha256": r["screenshot"]["sha256"],
         "width": r["screenshot"]["width"], "height": r["screenshot"]["height"], "goal": r["instruction"], "step_instruction": r["step_instruction"], "history": hist, "target": target(r)}
    d.update(extra or {}); return d


rng = random.Random(SEED); train_idx = [i for i, r in enumerate(rows) if r["split"] == "train"]; val_idx = [i for i, r in enumerate(rows) if r["split"] == "validation"]
review_eps = set()
for t in json.load(open(V2 / "R2/tasks_v2.json")):
    for k in ("source_id", "partner_source_id"):
        review_eps.add(t["data"][k].split(":")[1])
probe = []; used_eps = set()
for c in range(5):
    cand = [i for i in train_idx if first[i] == c and rows[i]["episode_id"] not in review_eps]; rng.shuffle(cand); n = 0
    for i in cand:
        if rows[i]["episode_id"] in used_eps: continue
        used_eps.add(rows[i]["episode_id"]); probe.append(make(i, {"probe_cell": CELLS[c]})); n += 1
        if n == PER_CELL: break
    assert n == PER_CELL
pool = [i for i in train_idx if rows[i]["episode_id"] not in used_eps and rows[i]["episode_id"] not in review_eps]
train = [make(i) for i in sorted(rng.sample(pool, N_TRAIN))]
files = {"train_subset.jsonl": train, "eval_validation.jsonl": [make(i) for i in val_idx], "eval_probe_labelled.jsonl": probe}
man = {"seed": SEED, "source_records_sha256": hashlib.sha256((V2 / "A/records.jsonl").read_bytes()).hexdigest(), "test_split_read": False, "files": {}}
for name, data in files.items():
    assert all(d["split"] in ("train", "validation") for d in data); p = HERE / "data" / name
    p.write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in data))
    man["files"][name] = {"rows": len(data), "episodes": len({d["episode_id"] for d in data}), "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "action_counts": dict(collections.Counter(d["target"]["action"] for d in data)),
                          "rows_with_history": sum(bool(d["history"]) for d in data)}
assert not ({d["episode_id"] for d in train} & {d["episode_id"] for d in probe})
(HERE / "data/manifest.json").write_text(json.dumps(man, indent=1)); print(json.dumps(man, indent=1))
