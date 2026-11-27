"""Stratified 120-step human-audit sample (CPU; no Label Studio call; nothing is uploaded or created).

Drawn from lora/data/eval_probe_labelled.jsonl: 600 held-out TRAIN steps (120 per probe cell, one per episode), which
are excluded from LoRA training and are also evaluated by every masked-input run. So each audited step will have a
frozen-probe category, VLM predictions under three input conditions, and a human judgement.
24 steps per cell x 5 cells = 120, fixed seed, presentation order shuffled.
Outputs
  audit_items.jsonl        what the reviewer sees: screenshot, goal, step instruction, recorded action, previous actions/screens. NO model output, NO category.
  audit_key_private.jsonl  item id -> probe category and per-input probe correctness. Kept apart from the reviewer file and from future human labels.
"""
import hashlib, json, pathlib, random
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parents[1]; V2 = RR.parent / "v2"
SEED, PER = 20261125, 24
rows = [json.loads(l) for l in open(RR / "lora/data/eval_probe_labelled.jsonl")]
rec = {}; order = []
for i, l in enumerate(open(V2 / "A/records.jsonl")):
    r = json.loads(l); rec[r["source_id"]] = (i, r); order.append(r["source_id"])
lad = np.load(RR / "audit/ladder_train_oof.npz"); rng = random.Random(SEED); items, key = [], []
cells = sorted({r["probe_cell"] for r in rows})
for c in cells:
    for r in rng.sample([x for x in rows if x["probe_cell"] == c], PER):
        i, full = rec[r["source_id"]]; ep, st = r["episode_id"], r["step_id"]
        prev = [rec[f"ac:{ep}:{k}"][1] for k in range(max(0, st - 3), st) if f"ac:{ep}:{k}" in rec]
        iid = "audit_" + hashlib.sha256((str(SEED) + r["source_id"]).encode()).hexdigest()[:10]
        items.append({"item_id": iid, "source_id": r["source_id"], "episode_goal": r["goal"], "step_instruction": r["step_instruction"], "recorded_action": full["action"], "screenshot": r["screenshot"],
                      "screenshot_sha256": r["screenshot_sha256"], "width": r["width"], "height": r["height"], "step_index_in_episode": st,
                      "previous_steps": [{"step_instruction": p["step_instruction"], "action": p["action"], "screenshot": p["screenshot"]["path"]} for p in prev],
                      "provenance": "publisher human demonstration (AndroidControl train); not human-approved by us"})
        key.append({"item_id": iid, "source_id": r["source_id"], "probe_cell": c, "probe_step_correct": {k: float(lad[k][i]) for k in ("S", "S_G", "S_G_H3", "S_L")}, "label_source": "frozen-feature probes, single seed, episode cross-fitted"})
perm = list(range(len(items))); rng.shuffle(perm)
(HERE / "audit_items.jsonl").write_text("".join(json.dumps(items[i], ensure_ascii=False) + "\n" for i in perm))
(HERE / "audit_key_private.jsonl").write_text("".join(json.dumps(k, ensure_ascii=False) + "\n" for k in sorted(key, key=lambda k: k["item_id"])))
import collections
print(len(items), collections.Counter(k["probe_cell"] for k in key), collections.Counter(i["recorded_action"]["action_type"] for i in items), "with previous steps:", sum(bool(i["previous_steps"]) for i in items),
      "missing screenshots:", sum(not (RR.parents[2] / i["screenshot"]).exists() for i in items))
for f in ("audit_items.jsonl", "audit_key_private.jsonl"): print(f, hashlib.sha256((HERE / f).read_bytes()).hexdigest())
