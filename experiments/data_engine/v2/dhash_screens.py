"""CPU perceptual hashes (16x16 difference hash, 256 bit) for every unique converted screenshot, all splits.
Pixel-only: no instruction, action or model embedding is read, so test screenshots can be audited for
near-duplicate leakage without entering any learned representation.
Output: v2/splits/dhash.npz {sha: <U64[n], bits: uint64[n,4]}
"""
import glob
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
DE = ROOT / "experiments/data_engine"


def dh(item):
    sha, path = item
    try:
        im = Image.open(ROOT / path).convert("L").resize((17, 16), Image.BILINEAR)
        a = np.asarray(im, dtype=np.int16)
        bits = (a[:, 1:] > a[:, :-1]).reshape(-1)
        return sha, np.packbits(bits).view(">u8").astype(np.uint64)
    except Exception as e:  # noqa: BLE001
        return sha, None


if __name__ == "__main__":
    shots = {}
    for f in sorted(glob.glob(str(DE / "data/android_control/android_control-*.jsonl"))):
        for line in open(f):
            r = json.loads(line)
            for k in ("screenshot", "next_screenshot"):
                if r[k]:
                    shots[r[k]["sha256"]] = r[k]["path"]
    items = sorted(shots.items())
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 64) as p:
        res = p.map(dh, items, chunksize=256)
    ok = [(s, b) for s, b in res if b is not None]
    out = DE / "v2/splits"; out.mkdir(parents=True, exist_ok=True)
    np.savez(out / "dhash.npz", sha=np.array([s for s, _ in ok]), bits=np.stack([b for _, b in ok]))
    print("DHASH_DONE", len(ok), "ok", len(res) - len(ok), "unreadable", flush=True)
