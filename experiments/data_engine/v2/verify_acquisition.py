"""Phase 1 — verify the AndroidControl acquisition (CPU only).

Per shard: exact upstream size, md5 + crc32c against GCS object metadata, local sha256, complete TFRecord framing
(every record length/payload CRC checked to end of gzip stream), per-episode field inventory.
Writes v2/acquisition/shard-XXXXX.json (per shard) and v2/acquisition/episodes.jsonl (one row per source episode,
no screenshots/actions content — only ids, counts, split, exclusion reason).
Run with review-env python:  PYTHONPATH=src python verify_acquisition.py
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import google_crc32c
import requests

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from androidcontrol_annotation.sources import decode, iter_shard  # noqa: E402

RAW = ROOT / "experiments/data_engine/raw/android_control"
OUT = ROOT / "experiments/data_engine/v2/acquisition"
API = "https://storage.googleapis.com/storage/v1/b/gresearch/o"
REQUIRED = ("episode_id", "goal", "screenshots", "actions", "step_instructions")


def work(args):
    name, meta = args
    dst = OUT / f"{name}.json"
    if dst.exists():
        return json.loads(dst.read_text())
    p = RAW / name
    sha, md5, crc = hashlib.sha256(), hashlib.md5(), google_crc32c.Checksum()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            sha.update(chunk); md5.update(chunk); crc.update(chunk)
    res = {"name": name, "local_bytes": p.stat().st_size, "upstream_bytes": int(meta["size"]), "generation": meta.get("generation"),
           "sha256": sha.hexdigest(), "md5_b64": base64.b64encode(md5.digest()).decode(), "upstream_md5_b64": meta.get("md5Hash"),
           "crc32c_b64": base64.b64encode(crc.digest()).decode(), "upstream_crc32c_b64": meta.get("crc32c")}
    res["size_ok"] = res["local_bytes"] == res["upstream_bytes"]
    res["md5_ok"] = res["md5_b64"] == res["upstream_md5_b64"] if res["upstream_md5_b64"] else None
    res["crc32c_ok"] = res["crc32c_b64"] == res["upstream_crc32c_b64"]
    eps, framing_error = [], None
    try:
        for payload in iter_shard(p, None):  # validates TFRecord header+payload CRCs; raises on truncation
            f_, _ = decode(payload)
            missing = [k for k in REQUIRED if k not in f_]
            row = {"shard": name, "episode_id": str(f_["episode_id"][0]) if "episode_id" in f_ else None,
                   "payload_sha256": hashlib.sha256(payload).hexdigest(), "missing_fields": missing,
                   "n_screenshots": len(f_.get("screenshots", [])), "n_actions": len(f_.get("actions", [])),
                   "n_step_instructions": len(f_.get("step_instructions", [])), "n_trees": len(f_.get("accessibility_trees", []))}
            if not missing:
                acts = [json.loads(a) for a in f_["actions"]]
                row["action_types"] = [a.get("action_type") for a in acts]
                row["screens_eq_actions_plus_1"] = row["n_screenshots"] == row["n_actions"] + 1
                row["steps_eq_actions"] = row["n_step_instructions"] == row["n_actions"]
                row["empty_step_instructions"] = sum(1 for s in f_["step_instructions"] if not s.strip())
            eps.append(row)
    except Exception as e:  # noqa: BLE001
        framing_error = f"{type(e).__name__}: {e}"
    res["framing_complete"] = framing_error is None
    res["framing_error"] = framing_error
    res["records"] = len(eps)
    (OUT / f"{name}.episodes.jsonl").write_text("".join(json.dumps(e) + "\n" for e in eps))
    dst.write_text(json.dumps(res, indent=1))
    return res


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = requests.get(API, params={"prefix": "android_control/", "fields": "items(name,size,md5Hash,crc32c,generation,updated)"}, timeout=60).json()["items"]
    (OUT / "upstream_listing.json").write_text(json.dumps(items, indent=1))
    meta = {i["name"].split("/")[-1]: i for i in items}
    names = [f"android_control-{i:05d}-of-00020" for i in range(20)]
    with ProcessPoolExecutor(20) as ex:
        for r in ex.map(work, [(n, meta[n]) for n in names]):
            print(r["name"], "size_ok", r["size_ok"], "md5_ok", r["md5_ok"], "crc_ok", r["crc32c_ok"], "framing", r["framing_complete"], "records", r["records"], flush=True)
    for n in ("splits.json", "test_subsplits.json"):
        b = (RAW / n).read_bytes()
        m = meta[n]
        print(n, "size_ok", len(b) == int(m["size"]), "md5_ok", base64.b64encode(hashlib.md5(b).digest()).decode() == m["md5Hash"], flush=True)
    print("VERIFY_DONE", flush=True)


if __name__ == "__main__":
    main()
