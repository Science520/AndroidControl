"""Check existing non-test membership only. Print counts, never IDs."""
from collections import Counter
from pathlib import Path
import json
from hashlib import sha256

ROOT = Path(__file__).resolve().parents[2]
V4 = ROOT / "research_reassessment_2027/history_acl_v4"
LOCKS = json.loads((V4 / "EVAL_LOCK.json").read_bytes())["hashes"]


def locked(name):
    raw = (V4/"private"/name).read_bytes()
    assert sha256(raw).hexdigest() == LOCKS["private/"+name]
    return json.loads(raw)


def main():
    assert __debug__
    e = {r["source_id"] for r in locked("E.cases")}
    n = {r["source_id"] for r in locked("N.cases")}
    assert len(e)==490 and len(n)==562
    print("Verified hashes of E and N. Reading local train and validation membership.", flush=True)
    for split, expected in [("train",e),("validation",set())]:
        with (ROOT / f"v2/splits/{split}.jsonl").open() as f:
            subset = {r["source_id"]:str(r["episode_id"]) for r in map(json.loads, f) if r["source_id"] in e}
        assert set(subset)==expected
        print(f"E cuts in {split}={len(subset)}",flush=True)
        if split=="train":
            eval_ids = set(subset.values())
    data = ROOT / "research_reassessment_2027/lora/data"
    raw = (data/"train_subset.jsonl").read_bytes()
    assert sha256(raw).hexdigest() == json.loads((data/"manifest.json").read_bytes())["files"]["train_subset.jsonl"]["sha256"]
    train = list(map(json.loads,raw.splitlines()))
    ids = {i for i,k in locked("4101.plans")["50"]}
    train_ids = {str(train[i]["episode_id"]) for i in ids}
    assert len(ids)==3999 and len(eval_ids)==490 and not train_ids & eval_ids
    print("Training rows", dict(Counter(train[i]["split"] for i in ids)),
          "episodes",len(train_ids),"E episode overlap",len(train_ids & eval_ids),flush=True)
    go = ROOT / "second_dataset/gui_odyssey"
    allowed = set(map(str,json.loads((go/"eligible_episode_ids.json").read_bytes())))
    with (go/"common/records_eligible.jsonl").open() as f:
        selected = {r["source_id"]:str(r["episode_id"]) for r in map(json.loads,f) if r["source_id"] in n}
    assert set(selected)==n and len(set(selected.values()))==562 and set(selected.values()) <= allowed
    print(f"N cuts in GUIOdyssey eligible training intersection={len(selected)} of {len(allowed)}")
    print("PASS. Used the existing eligibility list. No official test labels or sealed files opened.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    main()
