"""Compare the initial Git inventory with Hub manifest(s), without fetching weights."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def report(models, data):
    with (HERE / "adapter-inventory.csv").open() as fp:
        rows = list(csv.DictReader(fp))
    missing, mismatch = [], []
    states, stages = 0, Counter()
    for r in rows:
        folder = r["directory"] + "/"
        entry = models.get(folder + "adapter_model.safetensors")
        if not entry or folder + "adapter_config.json" not in models:
            missing.append(folder)
            continue
        if (entry["bytes"], entry["sha256"]) != (int(r["weight_bytes"]), r["weight_sha256"]):
            mismatch.append(folder)
        stages[folder.split("/")[3]] += 1
        states += int(folder + "state.pt" in models)
    print("Initial adapters with config and matching digest", len(rows)-len(missing)-len(mismatch), "/", len(rows))
    print("Initial optimizer states", states, "/", sum(int(r["has_state"]) for r in rows))
    print("By stage", dict(sorted(stages.items())))
    print("Total archived adapters including newer waves", sum(k.endswith("/adapter_model.safetensors") for k in models))
    print("Dataset archives", len(data), "members", sum(len(v["files"]) for v in data.values()))
    for name in sorted({p.split("-")[0] for p in data}):
        print("Group", name, sum(v["bytes"] for p, v in data.items() if p.startswith(name + "-")), "bytes")
    if mismatch:
        raise ValueError(f"Different weights for {mismatch}")
    if missing:
        print("First missing directory", missing[0])
        return 1
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--local", type=Path, help="Directory containing both JSON indexes")
    args = ap.parse_args()
    if args.local:
        model_index = args.local / "adapter-index.json"
        data_index = args.local / "dataset-index.json"
    else:
        from huggingface_hub import hf_hub_download
        model_index = Path(hf_hub_download("Science520/AndroidControl-adapters", "adapter-index.json", token=True))
        data_index = Path(hf_hub_download("Science520/AndroidControl-reproduction", "dataset-index.json",
                                          repo_type="dataset", token=True))
    raise SystemExit(report(json.loads(model_index.read_bytes()), json.loads(data_index.read_bytes())))
