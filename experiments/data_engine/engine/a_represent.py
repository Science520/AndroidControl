"""Stage A — screenshot representation extraction (multi-GPU, sharded, resumable).

Per rank (one process per GPU):
  pass 1: unique screenshots (current + next) assigned by sha256 hash -> global visual embedding
  pass 2: records assigned round-robin -> target-crop visual embedding (around action point) + instruction text embedding

Launch:  bash engine/launch.sh a_represent --records R.jsonl --out OUT
Merge:   python -m engine.a_represent --records R.jsonl --out OUT --merge
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset

from engine.common import DEFAULT_MODEL, atomic_save_npz, canonical_action, image_path, load_records, log, write_json

CROP_W, CROP_H = 0.30, 0.12  # crop window (fraction of screen) around the action point


class ImageSet(Dataset):
    def __init__(self, items, crop=False):
        self.items, self.crop = items, crop

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        key, path, xy = self.items[i]
        try:
            im = Image.open(path).convert("RGB")
        except Exception:
            return key, None
        if self.crop:
            W, H = im.size
            cx, cy = xy[0] * W, xy[1] * H
            w, h = CROP_W * W, CROP_H * H
            box = (int(max(0, cx - w / 2)), int(max(0, cy - h / 2)), int(min(W, cx + w / 2)), int(min(H, cy + h / 2)))
            if box[2] - box[0] < 28 or box[3] - box[1] < 28:
                return key, None
            im = im.crop(box)
        return key, im


def collate(b):
    return [k for k, im in b if im is not None], [im for k, im in b if im is not None], [k for k, im in b if im is None]


class Encoder:
    def __init__(self, model_path, max_pixels, crop_pixels):
        from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration
        self.model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            model_path, torch_dtype=torch.bfloat16, device_map={"": "cuda:0"}, attn_implementation="sdpa",
            local_files_only=True).eval().requires_grad_(False)
        self.proc = AutoProcessor.from_pretrained(model_path, local_files_only=True)
        self.max_pixels, self.crop_pixels = max_pixels, crop_pixels

    @torch.inference_mode()
    def vision(self, images, max_pixels):
        inp = self.proc.image_processor(images=images, return_tensors="pt", min_pixels=16 * 28 * 28, max_pixels=max_pixels)
        grid = inp["image_grid_thw"]
        sizes = (grid.prod(-1) // 4).tolist()
        out = self.model.visual(inp["pixel_values"].to("cuda", torch.bfloat16), grid_thw=grid.to("cuda"))
        v = torch.stack([c.float().mean(0) for c in out.split(sizes)])
        return torch.nn.functional.normalize(v, dim=-1).half().cpu().numpy()

    def text(self, texts):
        D = self.model.config.hidden_size
        out = np.zeros((len(texts), D), np.float16)
        nz = [i for i, t in enumerate(texts) if t and t.strip()]
        if nz:
            out[nz] = self._text([texts[i] for i in nz])
        return out

    @torch.inference_mode()
    def _text(self, texts):
        tok = self.proc.tokenizer(texts, padding=True, truncation=True, max_length=128, return_tensors="pt").to("cuda")
        m = tok["attention_mask"]
        h = self.model.model(input_ids=tok["input_ids"], attention_mask=m, use_cache=False, return_dict=True).last_hidden_state
        v = (h.float() * m[..., None]).sum(1) / m.sum(1, keepdim=True)
        return torch.nn.functional.normalize(v, dim=-1).half().cpu().numpy()


def run_rank(args, rows):
    out = Path(args.out) / f"rank{args.rank:02d}"
    out.mkdir(parents=True, exist_ok=True)
    enc = Encoder(args.model, args.max_pixels, args.crop_pixels)
    # ---- pass 1: unique screenshots, assigned by hash so every rank agrees without coordination
    shots = {}
    for r in rows:
        for s in (r.get("screenshot"), r.get("next_screenshot")):
            if s and int(s["sha256"][:8], 16) % args.world == args.rank:
                shots[s["sha256"]] = str(image_path(s))
    keys = sorted(shots)
    for c0 in range(0, len(keys), args.chunk):
        f = out / f"screens-{c0:08d}.npz"
        if f.exists():
            continue
        items = [(k, shots[k], None) for k in keys[c0:c0 + args.chunk]]
        ks, vs, bad = [], [], []
        for k, ims, b in DataLoader(ImageSet(items), batch_size=args.batch, num_workers=args.workers, collate_fn=collate):
            bad += b
            if ims:
                ks += k
                vs.append(enc.vision(ims, args.max_pixels))
        atomic_save_npz(f, keys=np.array(ks), vecs=np.concatenate(vs) if vs else np.zeros((0, 1), np.float16), bad=np.array(bad))
        log(f"rank{args.rank} screens {min(c0 + args.chunk, len(keys))}/{len(keys)}")
    # ---- pass 2: per-record target crop + instruction text
    idx = np.arange(args.rank, len(rows), args.world)
    for c0 in range(0, len(idx), args.chunk):
        f = out / f"records-{c0:08d}.npz"
        if f.exists():
            continue
        ii = idx[c0:c0 + args.chunk]
        items = []
        for i in ii:
            act = canonical_action(rows[i])
            if act["xy"] is not None and rows[i].get("screenshot"):
                items.append((int(i), str(image_path(rows[i]["screenshot"])), act["xy"]))
        crop_idx, crop_vecs = [], []
        for k, ims, _ in DataLoader(ImageSet(items, crop=True), batch_size=args.batch, num_workers=args.workers, collate_fn=collate):
            if ims:
                crop_idx += k
                crop_vecs.append(enc.vision(ims, args.crop_pixels))
        texts = [rows[i].get("instruction") or "" for i in ii]
        tv = np.concatenate([enc.text(texts[j:j + 64]) for j in range(0, len(texts), 64)])
        step_texts = [rows[i].get("step_instruction") or "" for i in ii]
        sv = np.concatenate([enc.text(step_texts[j:j + 64]) for j in range(0, len(step_texts), 64)])
        atomic_save_npz(f, idx=ii, instr=tv, step_instr=sv, crop_idx=np.array(crop_idx, dtype=np.int64),
                        crop=np.concatenate(crop_vecs) if crop_vecs else np.zeros((0, tv.shape[1]), np.float16))
        log(f"rank{args.rank} records {min(c0 + args.chunk, len(idx))}/{len(idx)}")


def merge(args, rows):
    out = Path(args.out)
    keys, vecs = [], []
    for f in sorted(glob.glob(str(out / "rank*/screens-*.npz"))):
        z = np.load(f)
        if len(z["keys"]):
            keys += z["keys"].tolist()
            vecs.append(z["vecs"])
    S = np.concatenate(vecs)
    D = S.shape[1]
    key2i = {k: i for i, k in enumerate(keys)}
    n = len(rows)
    instr = np.zeros((n, D), np.float16); step = np.zeros((n, D), np.float16); crop = np.zeros((n, D), np.float16)
    for f in sorted(glob.glob(str(out / "rank*/records-*.npz"))):
        z = np.load(f)
        instr[z["idx"]] = z["instr"]; step[z["idx"]] = z["step_instr"]
        if len(z["crop_idx"]):
            crop[z["crop_idx"]] = z["crop"]
    sidx = np.array([key2i.get((r.get("screenshot") or {}).get("sha256"), -1) for r in rows])
    nidx = np.array([key2i.get((r.get("next_screenshot") or {}).get("sha256"), -1) for r in rows])
    np.save(out / "screen_table.npy", S)
    np.save(out / "instr.npy", instr); np.save(out / "step_instr.npy", step); np.save(out / "crop.npy", crop)
    np.save(out / "screen_idx.npy", sidx); np.save(out / "next_idx.npy", nidx)
    write_json(out / "screen_keys.json", keys)
    write_json(out / "summary.json", {"records": n, "unique_screens": len(keys), "dim": int(D),
                                      "missing_screen": int((sidx < 0).sum()), "with_crop": int((np.abs(crop).sum(1) > 0).sum()),
                                      "with_step_instruction": int(sum(bool(r.get("step_instruction")) for r in rows))})
    log(f"merged: {n} records, {len(keys)} screens, dim {D}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default=str(DEFAULT_MODEL))
    ap.add_argument("--rank", type=int, default=0)
    ap.add_argument("--world", type=int, default=1)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--chunk", type=int, default=2048)
    ap.add_argument("--max-pixels", type=int, default=448 * 28 * 28)
    ap.add_argument("--crop-pixels", type=int, default=96 * 28 * 28)
    ap.add_argument("--merge", action="store_true")
    a = ap.parse_args()
    rows = load_records(a.records)
    merge(a, rows) if a.merge else run_rank(a, rows)
