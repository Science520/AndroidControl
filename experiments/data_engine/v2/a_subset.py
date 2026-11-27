"""Stage A (v2) — assemble representations for the audited pools from the frozen v1 extraction (CPU only).

The v1 extraction (runs/androidcontrol_v1/A) embedded exactly official train + validation records; official test
records were filtered out before any model call. v2 keeps only records admitted by build_pools.py, uses the
STEP instruction as the instruction embedding (no goal fallback; goal kept separately for the high-level
ablation), and writes explicit provenance for every target-region crop.

Outputs in v2/A/: records.jsonl (train then validation), screen_table.npy, screen_idx/next_idx/prev1..3_idx.npy,
step_instr.npy, goal_instr.npy, crop.npy (pointer actions only), crop_provenance.jsonl, summary.json.
Temporal embedding of a step = screen_table[next_idx] - screen_table[screen_idx] (derived on demand).
"""
import json
import sys
from pathlib import Path

import numpy as np

DE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DE))
from engine.a_represent import CROP_H, CROP_W  # noqa: E402
from engine.common import canonical_action  # noqa: E402

V1, OUT, SP = DE / "runs/androidcontrol_v1/A", DE / "v2/A", DE / "v2/splits"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v1_ids = [json.loads(l)["source_id"] for l in open(DE / "runs/androidcontrol_v1/records.jsonl")]
    pos = {s: i for i, s in enumerate(v1_ids)}
    rows = [json.loads(l) for f in ("train.jsonl", "validation.jsonl") for l in open(SP / f)]
    assert all(r["split"] in ("train", "validation") for r in rows)
    idx = np.array([pos[r["source_id"]] for r in rows])
    S = np.load(V1 / "screen_table.npy", mmap_mode="r")
    sidx, nidx = np.load(V1 / "screen_idx.npy")[idx], np.load(V1 / "next_idx.npy")[idx]
    used = np.unique(np.concatenate([sidx, nidx[nidx >= 0]]))
    remap = -np.ones(len(S), np.int64); remap[used] = np.arange(len(used))
    np.save(OUT / "screen_table.npy", np.asarray(S[used]))
    keys = json.loads((V1 / "screen_keys.json").read_text())
    (OUT / "screen_keys.json").write_text(json.dumps([keys[i] for i in used]))
    sidx, nidx = remap[sidx], np.where(nidx >= 0, remap[np.maximum(nidx, 0)], -1)
    np.save(OUT / "screen_idx.npy", sidx); np.save(OUT / "next_idx.npy", nidx)
    # previous-step indices inside the same episode (records are stored in step order per episode)
    prev = -np.ones((3, len(rows)), np.int64)
    for i, r in enumerate(rows):
        for k in (1, 2, 3):
            j = i - k
            if j >= 0 and rows[j]["episode_id"] == r["episode_id"] and rows[j]["step_id"] == r["step_id"] - k:
                prev[k - 1, i] = j
    np.save(OUT / "prev_record_idx.npy", prev)
    np.save(OUT / "step_instr.npy", np.load(V1 / "step_instr.npy")[idx])
    np.save(OUT / "goal_instr.npy", np.load(V1 / "instr.npy")[idx])
    crop = np.load(V1 / "crop.npy")[idx]
    n_ptr = n_scroll = 0
    with open(OUT / "crop_provenance.jsonl", "w") as f, open(OUT / "records.jsonl", "w") as fr:
        for i, r in enumerate(rows):
            fr.write(json.dumps(r, ensure_ascii=False) + "\n")
            a = canonical_action(r); W, H = r["screenshot"]["width"], r["screenshot"]["height"]
            if a["type"] in ("tap", "long_press") and a["xy"] is not None:
                cx, cy = a["xy"][0] * W, a["xy"][1] * H; w, h = CROP_W * W, CROP_H * H
                box = [int(max(0, cx - w / 2)), int(max(0, cy - h / 2)), int(min(W, cx + w / 2)), int(min(H, cy + h / 2))]
                f.write(json.dumps({"source_id": r["source_id"], "screenshot_sha256": r["screenshot"]["sha256"], "box_xyxy_px": box,
                                    "basis": "fixed window (30% x 12% of screen) centred on the publisher-recorded action point",
                                    "source_action": r["action"], "human_verified_target_region": False}) + "\n")
                n_ptr += 1
            else:
                if np.abs(crop[i]).sum() > 0:
                    n_scroll += 1
                crop[i] = 0  # v1 embedded a screen-centre window for scrolls; that is not a target region -> dropped
    np.save(OUT / "crop.npy", crop)
    step = np.load(OUT / "step_instr.npy")
    summ = {"records": len(rows), "train": int(sum(r["split"] == "train" for r in rows)), "validation": int(sum(r["split"] == "validation" for r in rows)),
            "unique_screens": int(len(used)), "dim": int(S.shape[1]), "pointer_crops": n_ptr, "scroll_centre_crops_dropped": n_scroll,
            "records_with_zero_step_instruction_embedding": int((np.abs(step).sum(1) == 0).sum()),
            "encoder": "Qwen2.5-VL-3B-Instruct rev 66285546 frozen; vision = mean of merger tokens (max 448*28*28 px), text = masked mean of last decoder states; L2-normalised float16",
            "source_extraction": "runs/androidcontrol_v1/A (2026-11-17, run alongside the ECHO holder without a v3 lease)"}
    (OUT / "summary.json").write_text(json.dumps(summ, indent=1)); print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
