"""One offline Qwen v9 prediction from a PEFT adapter and cached Q400 input."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import torch
from peft import PeftModel
from transformers import AutoTokenizer, Qwen2_5_VLForConditionalGeneration

V = Path("experiments/data_engine/research_reassessment_2027/history_acl_v9/private")


def check(path, digest):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--base", type=Path, required=True)
    ap.add_argument("--adapter", type=Path, default=Path("bc00-1/acl9_bc00_1_0/3000"))
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    args = ap.parse_args()
    q = args.root / V
    folder = q / args.adapter
    hashes = json.loads((folder / "manifest.json").read_text())
    for name in ["adapter_config.json", "adapter_model.safetensors"]:
        check(folder / name, hashes[name])
    if args.index not in range(4400):
        raise ValueError("Expected a Q400 input index from 0 through 4399")
    item = json.loads((q / "b.eval").read_bytes())[args.index]
    if item["folder"] != "Q2":
        raise ValueError("Unexpected panel")
    pixels = q / "Q2" / f"{item['i']}.npy"
    check(pixels, item["pixels"])
    base = Qwen2_5_VLForConditionalGeneration.from_pretrained(
        args.base, local_files_only=True, torch_dtype=torch.bfloat16,
        attn_implementation="sdpa", device_map={"": args.device})
    tokenizer = AutoTokenizer.from_pretrained(args.base, local_files_only=True)
    model = PeftModel.from_pretrained(base, str(folder), is_trainable=False).eval()
    ids = torch.tensor([item["ids"]], device=args.device)
    with torch.inference_mode():
        y = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids),
                           image_grid_thw=torch.tensor([item["grid"]], device=args.device),
                           pixel_values=torch.from_numpy(np.load(pixels, allow_pickle=False)).to(args.device),
                           do_sample=False, use_cache=True, max_new_tokens=96,
                           pad_token_id=tokenizer.pad_token_id)
    answer = tokenizer.decode(y[0, ids.size(1):], skip_special_tokens=True)
    print(item["cell"], item["i"], answer)
    outputs = folder.parent / "outputs"
    if outputs.is_file():
        with outputs.open() as f:
            expected = json.loads(next(line for i, line in enumerate(f) if i == args.index))[2]
        print("Exact text match with archived batch", answer == expected)


if __name__ == "__main__":
    main()
