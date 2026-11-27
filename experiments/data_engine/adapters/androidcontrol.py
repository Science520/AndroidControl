"""AndroidControl full release -> common-schema JSONL (+ deduplicated PNGs).

Run with the review-env interpreter (has google_crc32c + vendored tf.train.Example proto):
  PYTHONPATH=src experiments/remote_a100/runtime/review-env/bin/python \
     experiments/data_engine/adapters/androidcontrol.py --raw RAW_DIR --out OUT_DIR [--jobs 20]

One output JSONL per shard (resumable: finished shards are skipped). Every step becomes a record with both the
episode goal (`instruction`) and the per-step human instruction (`step_instruction`). Official splits come from
splits.json. Episodes already used by the earlier annotation pilot are marked split="reserved_pilot" and are never
mined or trained on. Shards still downloading are skipped; rerun later.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from androidcontrol_annotation.sources import decode, iter_shard  # noqa: E402

RESERVED_INVENTORY = ROOT / "experiments/gui_factory/inventory/androidcontrol.json"


def reserved_ids() -> set[str]:
    inv = json.loads(RESERVED_INVENTORY.read_text())
    return {e for eps in inv["available_shards_episodes"].values() for e in eps}


def convert_shard(shard: str, raw: str, out: str, split_of: dict, reserved: set) -> str:
    src, dst = Path(raw) / shard, Path(out) / f"{shard}.jsonl"
    if dst.exists():
        return f"skip {shard} (done)"
    img_dir = Path(out) / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".jsonl.tmp")
    n_ep = n_rec = n_skip = 0
    with open(tmp, "w") as f:
        for payload in iter_shard(src, None):
            fields, _ = decode(payload)
            if any(k not in fields for k in ("episode_id", "goal", "screenshots", "actions", "step_instructions")):
                n_skip += 1  # publisher episode without actions/steps: nothing to learn from
                continue
            eid = str(fields["episode_id"][0])
            goal = fields["goal"][0].decode()
            shots = fields["screenshots"]
            W, H = fields["screenshot_widths"], fields["screenshot_heights"]
            actions = [json.loads(a) for a in fields["actions"]]
            steps = [s.decode() for s in fields["step_instructions"]]
            split = "reserved_pilot" if eid in reserved else split_of.get(eid, "unassigned")
            metas = []
            for k, png in enumerate(shots):
                h = hashlib.sha256(png).hexdigest()
                p = img_dir / h[:2] / f"{h}.png"
                if not p.exists():
                    p.parent.mkdir(exist_ok=True)
                    t = p.with_suffix(f".{os.getpid()}.tmp")
                    t.write_bytes(png)
                    os.replace(t, p)
                metas.append({"path": str(p.relative_to(ROOT)), "sha256": h, "width": int(W[k]), "height": int(H[k])})
            for k, act in enumerate(actions):
                rec = {
                    "dataset_id": "android_control", "source_id": f"ac:{eid}:{k}", "episode_id": eid, "step_id": k,
                    "screenshot": metas[k], "next_screenshot": metas[k + 1] if k + 1 < len(metas) else None,
                    "instruction": goal, "step_instruction": steps[k] if k < len(steps) else None,
                    "action": act, "accessibility_tree": None, "app_id": None, "split": split,
                    "source_hash": hashlib.sha256(payload).hexdigest(), "license": "Apache-2.0 (see dataset card; paper datasheet notes non-commercial use)",
                    "provenance": {"annotation_channel": "publisher_human_demonstration", "source_shard": f"gs://gresearch/android_control/{shard}",
                                   "human_approved": False, "instruction_scope": "episode_goal+step_instruction"},
                }
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                n_rec += 1
            n_ep += 1
    os.replace(tmp, dst)
    return f"{shard}: {n_ep} episodes, {n_rec} steps, {n_skip} skipped (missing fields)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--jobs", type=int, default=20)
    ap.add_argument("--shards", nargs="*", default=None)
    a = ap.parse_args()
    raw = Path(a.raw)
    splits = json.loads((raw / "splits.json").read_text())
    split_of = {str(e): {"train": "train", "validation": "validation", "test": "test"}.get(k, k) for k, ids in splits.items() for e in ids}
    reserved = reserved_ids()
    done_log = (raw / "download.log").read_text() if (raw / "download.log").exists() else ""
    shards = a.shards or [f"android_control-{i:05d}-of-00020" for i in range(20) if f"done android_control-{i:05d}-of-00020" in done_log]
    Path(a.out).mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(a.jobs) as ex:
        for msg in ex.map(convert_shard, shards, [a.raw] * len(shards), [a.out] * len(shards), [split_of] * len(shards), [reserved] * len(shards)):
            print(msg, flush=True)


if __name__ == "__main__":
    main()
