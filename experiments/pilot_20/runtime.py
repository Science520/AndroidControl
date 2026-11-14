"""Inference side: only screenshot bytes and one instruction reach the model.

Weights must already exist locally. This module has no download function and
does not receive evaluator ground truth, annotations, or group descriptions.
"""
from __future__ import annotations

import importlib.metadata
import json
import time
from pathlib import Path

from PIL import Image

from common import load_jsonl, object_hash, sha256

PROMPT = '''Locate the single screen control requested by the instruction in the image.
Return exactly one JSON object, without reasoning or Markdown.
For a click: {"state":"click","x":0.5,"y":0.5}.
x and y must be numbers in [0,1], measured from the left and top of the image.
If the requested action cannot be grounded from this image, return
{"state":"abstain","reason":"brief reason"}.
Instruction (JSON string): {instruction}'''


def build_prompt(instruction):
    # replace rather than format: literal JSON braces in the fixed template.
    return PROMPT.replace("{instruction}", json.dumps(instruction, ensure_ascii=False))


def load_inputs(path, image_root):
    image_root = Path(image_root).resolve()
    rows = load_jsonl(path)
    seen = set()
    for row in rows:
        if set(row) != {"example_id", "input"} or set(row["input"]) != {"raw_screenshot", "current_instruction"}:
            raise ValueError("Unexpected model input keys; evaluator metadata must remain separate")
        if row["example_id"] in seen:
            raise ValueError("Duplicate example ID")
        seen.add(row["example_id"])
        image = (image_root / row["input"]["raw_screenshot"]).resolve()
        if not image.is_relative_to(image_root) or not image.is_file() or image.suffix != ".png":
            raise ValueError("Model image path must resolve to a PNG inside the dataset")
        if sha256(image) != image.stem:
            raise ValueError("Screenshot bytes differ from content-addressed filename")
        if not isinstance(row["input"]["current_instruction"], str) or not row["input"]["current_instruction"].strip():
            raise ValueError("Exactly one nonempty instruction is required")
    return rows


def inspect_local_weights(model, expected_files):
    path = model.get("local_path")
    if not path:
        return {"available": False, "reason": "local_path_not_configured"}
    root = Path(path).expanduser().resolve()
    if not root.is_dir():
        return {"available": False, "reason": "local_weights_missing", "path": str(root)}
    if not expected_files:
        return {"available": False, "reason": "no_pinned_weight_hashes"}
    for entry in expected_files:
        file = (root / entry["path"]).resolve()
        if not file.is_relative_to(root) or not file.is_file() or sha256(file) != entry["sha256"]:
            return {"available": False, "reason": "weight_missing_or_hash_mismatch", "file": entry["path"]}
    files = {str(p.relative_to(root)): sha256(p) for p in sorted(root.rglob("*")) if p.is_file() and p.suffix in {".json", ".txt", ".model", ".safetensors", ".tiktoken"}}
    return {"available": True, "path": str(root), "files": files, "checkpoint_hash": object_hash(files)}


class TransformersLocal:
    """Documented Transformers adapter; live compatibility remains untested here."""
    def __init__(self, config, checked_weights):
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor
        self.torch = torch
        self.config = config
        self.device = config.get("device", "mps")
        if self.device == "mps" and not torch.backends.mps.is_available():
            raise RuntimeError("MPS backend unavailable")
        if self.device == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("CUDA backend unavailable")
        dtype_name = config.get("dtype", "float16")
        dtype = {"float16": torch.float16, "bfloat16": torch.bfloat16, "float32": torch.float32}[dtype_name]
        torch.manual_seed(config.get("seed", 13))
        torch.use_deterministic_algorithms(True)
        if self.device == "cuda":
            torch.backends.cuda.matmul.allow_tf32 = False
        root = checked_weights["path"]
        self.processor = AutoProcessor.from_pretrained(root, local_files_only=True, trust_remote_code=False, **config.get("processor_kwargs", {}))
        self.model = AutoModelForImageTextToText.from_pretrained(root, local_files_only=True, trust_remote_code=False,
                    dtype=dtype, attn_implementation="sdpa", low_cpu_mem_usage=True).to(self.device).eval()
        self.environment = {"torch": importlib.metadata.version("torch"), "transformers": importlib.metadata.version("transformers"),
                            "device": self.device, "dtype": dtype_name, "deterministic_algorithms": True,
                            "model_class": type(self.model).__name__, "processor_class": type(self.processor).__name__,
                            "generation": {"do_sample": False, "num_beams": 1, "max_new_tokens": config.get("max_new_tokens", 128)},
                            "processor_config": self.processor.to_dict() if hasattr(self.processor, "to_dict") else "see hashed local processor config"}

    def predict(self, image_path, instruction):
        torch = self.torch
        with Image.open(image_path) as raw:
            image = raw.convert("RGB")
        prompt = build_prompt(instruction)
        messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}]
        text = self.processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        batch = self.processor(text=[text], images=[image], return_tensors="pt")
        tensor_shapes = {k: list(v.shape) for k, v in batch.items() if hasattr(v, "shape")}
        batch = batch.to(self.device)
        with torch.inference_mode():
            outputs = self.model.generate(**batch, do_sample=False, num_beams=1, max_new_tokens=self.config.get("max_new_tokens", 128))
        raw_output = self.processor.batch_decode(outputs[:, batch["input_ids"].shape[1]:], skip_special_tokens=True, clean_up_tokenization_spaces=False)[0]
        return raw_output, {"original_resolution": list(image.size), "tensor_shapes": tensor_shapes,
                            "prompt_sha256": object_hash(prompt), "external_crop": False,
                            "preprocessing": "RGB conversion and pinned native processor; no task-specific crop"}


def infer(model, checked_weights, inputs_path, dataset_root, parse):
    rows = load_inputs(inputs_path, dataset_root)
    if not rows:
        return [], {"status": "blocked_no_approved_data", "model_loaded": False}
    if not checked_weights.get("available"):
        return [], {"status": "blocked_no_local_weights", "reason": checked_weights["reason"], "model_loaded": False}
    try:
        backend = TransformersLocal(model, checked_weights)
    except Exception as exc:
        return [], {"status": "failed_backend_initialization", "error_type": type(exc).__name__, "error": str(exc), "model_loaded": False}
    predictions = []
    for row in rows:
        started = time.monotonic()
        try:
            raw, preprocessing = backend.predict(Path(dataset_root) / row["input"]["raw_screenshot"], row["input"]["current_instruction"])
        except Exception as exc:
            return predictions, {"status": "failed_inference", "completed": len(predictions), "failed_example_id": row["example_id"],
                                  "error_type": type(exc).__name__, "error": str(exc), "environment": backend.environment,
                                  "partial_predictions_are_not_primary_results": True, "model_loaded": True}
        gid, slot = row["example_id"].rsplit(":", 1)
        predictions.append({"model_id": model["id"], "group_id": gid, "variant_id": slot, "example_id": row["example_id"],
                            "action": parse(raw, model["output_adapter"]), "raw_response": raw,
                            "latency_seconds": time.monotonic()-started, "preprocessing": preprocessing})
    return predictions, {"status": "succeeded", "completed": len(predictions), "model_loaded": True, "environment": backend.environment}
