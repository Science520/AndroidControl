"""Transplant validity check (CPU, pixels only). A transplant moves record SRC's (step instruction, action) onto
record DST's screenshot. For pointer actions we compare the pixel window around SRC's action point in both
screenshots: if the window differs, the instructed target is not demonstrably present on DST -> invalid.
Verdicts (all still machine-generated, unverified):
  region_match          same resolution, mean abs grey difference of the target window <= 8/255
  invalid_region_differs
  invalid_resolution_mismatch
  no_target_region      non-pointer action (type/scroll/back/open_app/wait): cannot be checked by region
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

from lib import V2, Data

ROOT = Path(__file__).resolve().parents[3]
CW, CH, THR = 0.30, 0.12, 8.0
D = None


def check(pair):
    src, dst = pair
    a, rs, rd = D.acts[src], D.rows[src], D.rows[dst]
    if a["type"] not in ("tap", "long_press") or a["xy"] is None:
        return src, dst, "no_target_region", -1.0
    if (rs["screenshot"]["width"], rs["screenshot"]["height"]) != (rd["screenshot"]["width"], rd["screenshot"]["height"]):
        return src, dst, "invalid_resolution_mismatch", -1.0
    W, H = rs["screenshot"]["width"], rs["screenshot"]["height"]; cx, cy = a["xy"][0] * W, a["xy"][1] * H
    box = (int(max(0, cx - CW * W / 2)), int(max(0, cy - CH * H / 2)), int(min(W, cx + CW * W / 2)), int(min(H, cy + CH * H / 2)))
    p = [np.asarray(Image.open(ROOT / r["screenshot"]["path"]).convert("L").crop(box), dtype=np.float32) for r in (rs, rd)]
    mad = float(np.abs(p[0] - p[1]).mean())
    return src, dst, "region_match" if mad <= THR else "invalid_region_differs", mad


if __name__ == "__main__":
    D = Data()
    E = np.load(V2 / "C/edges.npz")
    m = (E["type"] == 1) & (E["same_ep"] == 0) & (E["tier"] <= 1)
    pairs = [(int(i), int(j)) for i, j in zip(E["i"][m], E["j"][m])] + [(int(j), int(i)) for i, j in zip(E["i"][m], E["j"][m])]
    cap = int(sys.argv[1]) if len(sys.argv) > 1 else 40000
    if len(pairs) > cap:
        pairs = [pairs[k] for k in np.random.default_rng(0).choice(len(pairs), cap, replace=False)]
    with Pool(64) as p:
        res = p.map(check, pairs, chunksize=64)
    out = V2 / "C/transplants_checked.jsonl"
    with open(out, "w") as f:
        for src, dst, verdict, mad in res:
            f.write(json.dumps({"instruction_action_from": D.rows[src]["source_id"], "screen_from": D.rows[dst]["source_id"], "src": src, "dst": dst,
                                "verdict": verdict, "target_window_mean_abs_diff": round(mad, 2), "status": "machine_candidate_unverified"}) + "\n")
    import collections
    c = collections.Counter(v for _, _, v, _ in res)
    (V2 / "C/transplant_summary.json").write_text(json.dumps({"candidate_transplants_total(2 directions)": int(2 * m.sum()), "checked": len(res), "verdicts": dict(c), "threshold_mean_abs_grey": THR}, indent=1))
    print("TRANSPLANT_DONE", dict(c))
