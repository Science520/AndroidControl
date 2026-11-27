"""Shared utilities for the GUI data engine.

Every stage reads common-schema JSONL records (experiments/gui_factory/datasets/common_schema.json)
and writes sharded, resumable outputs keyed by row index into a frozen record list.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]  # .../AndroidControl
DEFAULT_MODEL = ROOT / "experiments/remote_a100/runtime/models/qwen25_vl_3b/66285546d2b821cf421d4f5eb2576359d3770cd3"

# Canonical action vocabulary shared across AITW / AndroidControl / AMEX / CMGUI.
ACTION_TYPES = ["tap", "swipe", "type", "back", "home", "enter", "complete", "impossible", "long_press", "open_app", "wait", "other"]
A2I = {a: i for i, a in enumerate(ACTION_TYPES)}
AITW_TYPES = {3: "type", 5: "back", 6: "home", 7: "enter", 10: "complete", 11: "impossible"}
SWIPE_EPS = 0.04  # AITW convention: touch/lift displacement threshold separating tap and swipe


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_records(paths: list[str]) -> list[dict]:
    rows = []
    for p in paths:
        with open(p) as f:
            rows.extend(json.loads(line) for line in f if line.strip())
    return rows


def image_path(s: dict) -> Path:
    p = Path(s["path"])
    return p if p.is_absolute() else ROOT / p


def canonical_action(rec: dict) -> dict:
    """Map a source action to {type, xy, xy_end, text}. xy are normalized (x, y) in [0,1]."""
    a = rec.get("action") or {}
    out = {"type": "other", "xy": None, "xy_end": None, "text": ""}
    if "action_type" in a and isinstance(a["action_type"], int):  # AITW
        t = a["action_type"]
        if t == 4:
            ty, tx = a["yx_touch"]
            ly, lx = a["yx_lift"]
            moved = ((ty - ly) ** 2 + (tx - lx) ** 2) ** 0.5 > SWIPE_EPS
            out.update(type="swipe" if moved else "tap", xy=[tx, ty], xy_end=[lx, ly])
        else:
            out["type"] = AITW_TYPES.get(t, "other")
        out["text"] = a.get("type_action") or ""
        return out
    # Generic (AndroidControl / AMEX / Uni-GUI): best-effort field mapping.
    t = str(a.get("action_type") or a.get("type") or "other").lower()
    alias = {"click": "tap", "touch": "tap", "scroll": "swipe", "input_text": "type", "navigate_back": "back",
             "navigate_home": "home", "status": "complete", "task_complete": "complete", "long_press": "long_press",
             "open_app": "open_app", "wait": "wait", "press_enter": "enter"}
    out["type"] = alias.get(t, t if t in A2I else "other")
    w = (rec.get("screenshot") or {}).get("width") or 1
    h = (rec.get("screenshot") or {}).get("height") or 1
    if a.get("x") is not None and a.get("y") is not None:
        x, y = float(a["x"]), float(a["y"])
        out["xy"] = [x / w, y / h] if x > 1 or y > 1 else [x, y]
    out["text"] = a.get("text") or a.get("app_name") or ""
    if out["type"] == "swipe" and a.get("direction") in SCROLL_DIR:  # AndroidControl scroll: direction only
        dx, dy = SCROLL_DIR[a["direction"]]
        out["xy"], out["xy_end"] = [0.5, 0.5], [0.5 + 0.25 * dx, 0.5 + 0.25 * dy]
    return out


SCROLL_DIR = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


def action_features(act: dict) -> np.ndarray:
    """Fixed (non-learned) action featurization: type one-hot + start/end point + direction + has-text."""
    v = np.zeros(len(ACTION_TYPES) + 7, dtype=np.float32)
    v[A2I.get(act["type"], A2I["other"])] = 1
    k = len(ACTION_TYPES)
    if act["xy"] is not None:
        v[k:k + 2] = act["xy"]
        v[k + 6] = 1
    if act["xy_end"] is not None:
        v[k + 2:k + 4] = act["xy_end"]
        if act["xy"] is not None:
            v[k + 4:k + 6] = np.subtract(act["xy_end"], act["xy"])
    return v


def actions_equivalent(a: dict, b: dict, radius: float = 0.07) -> bool:
    if a["type"] != b["type"]:
        return False
    if a["type"] in ("type", "open_app"):
        return a["text"].strip().lower() == b["text"].strip().lower()
    if a["type"] == "swipe" and a["xy_end"] is not None and b["xy_end"] is not None:
        da, db = np.subtract(a["xy_end"], a["xy"]), np.subtract(b["xy_end"], b["xy"])
        return float(da @ db) > 0.5 * float(np.linalg.norm(da) * np.linalg.norm(db))  # same direction (within ~60°)
    if a["xy"] is not None and b["xy"] is not None:
        return float(np.hypot(a["xy"][0] - b["xy"][0], a["xy"][1] - b["xy"][1])) <= radius
    return True


def shard_indices(n: int, rank: int, world: int) -> np.ndarray:
    return np.arange(rank, n, world)


def atomic_save_npz(path: Path, **arrays) -> None:
    tmp = path.with_name(path.name + ".tmp.npz")
    np.savez(tmp, **arrays)
    os.replace(tmp, path)


def write_json(path: Path, obj) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False))
    os.replace(tmp, path)
