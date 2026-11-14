"""Scoped hardware/model inventory. Public metadata only; never download weights."""
from __future__ import annotations

import importlib.metadata as metadata
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

import requests

from common import dump, utcnow
from runtime import inspect_local_weights

PACKAGES = ("torch", "torchvision", "transformers", "accelerate", "mlx", "mlx-vlm", "mlx-lm", "safetensors", "huggingface-hub", "numpy", "pandas", "Pillow", "PyYAML", "label-studio", "label-studio-sdk")


def hardware():
    result = {"observed_at": utcnow(), "platform": platform.platform(), "python": platform.python_version(), "executable": sys.executable}
    for key in ("hw.memsize", "hw.ncpu", "machdep.cpu.brand_string"):
        r = subprocess.run(["/usr/sbin/sysctl", "-n", key], capture_output=True, text=True)
        result[key] = r.stdout.strip() if r.returncode == 0 else "unavailable_in_sandbox"
    r = subprocess.run(["system_profiler", "SPDisplaysDataType", "-json"], capture_output=True, text=True)
    try:
        displays = json.loads(r.stdout).get("SPDisplaysDataType", [])
        result["gpu"] = [{k: g[k] for k in ("sppci_model", "sppci_cores", "spdisplays_chipset-model", "spdisplays_metal", "spdisplays_metalfamily", "spdisplays_vram", "spdisplays_vram_shared") if k in g} for g in displays]
    except ValueError:
        result["gpu"] = "not_detected"
    result["memory_model"] = "Apple unified memory; not separate GPU VRAM plus RAM" if platform.machine() == "arm64" and platform.system() == "Darwin" else "inspect GPU record"
    result["packages"] = {}
    for package in PACKAGES:
        try:
            result["packages"][package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            result["packages"][package] = None
    result["installed_distributions"] = sorted({(d.metadata["Name"], d.version) for d in metadata.distributions() if d.metadata.get("Name")})
    disk = shutil.disk_usage(Path(__file__).parent)
    result["storage_bytes"] = {"total": disk.total, "free": disk.free}
    roots = [Path.home()/p for p in (".cache/huggingface", ".lmstudio/models", ".ollama/models", "Library/Caches/huggingface")]
    roots += [Path(os.environ[k]).expanduser() for k in ("HF_HOME", "HUGGINGFACE_HUB_CACHE", "TRANSFORMERS_CACHE", "OLLAMA_MODELS") if os.environ.get(k)]
    result["model_cache_search"] = []
    for root in dict.fromkeys(roots):
        files = []
        if root.is_dir():
            files = [str(p) for p in root.rglob("*") if p.is_file() and p.suffix in {".safetensors", ".gguf", ".bin", ".pt", ".pth"}]
        result["model_cache_search"].append({"path": str(root), "exists": root.exists(), "weight_files": files})
    result["scope_note"] = "Active project Python environment, standard caches, declared cache overrides, and explicitly configured local model directories. This is not a filesystem-wide guarantee."
    return result


def inventory(models, out, offline=False):
    out = Path(out)
    machine = hardware()
    dump(out / "hardware.json", machine)
    records = []
    for model in models:
        url = f"https://huggingface.co/api/models/{model['repo_id']}/revision/{model['revision']}"
        record = {"model_id": model["id"], "repo_id": model["repo_id"], "revision": model["revision"],
                  "source": "https://huggingface.co/"+model["repo_id"], "metadata_url": url, "weights_downloaded": False}
        try:
            if offline:
                raise RuntimeError("metadata_lookup_disabled_offline")
            response = requests.get(url, params={"blobs": "true"}, timeout=25)
            response.raise_for_status()
            raw = response.json()
            if raw["sha"] != model["revision"]:
                raise ValueError("Model metadata revision differs from pinned revision")
            tensors = raw.get("safetensors", {})
            files = [{"path": f["rfilename"], "bytes": f.get("size"), "sha256": f.get("lfs", {}).get("sha256")} for f in raw.get("siblings", []) if f["rfilename"].endswith(".safetensors")]
            if not files or any(not f["sha256"] or not isinstance(f["bytes"], int) for f in files):
                raise ValueError("Missing weight file sizes or SHA256 metadata")
            record.update(weight_files=files, weight_file_bytes=sum(f["bytes"] for f in files), tensor_parameters=tensors)
            parameters = tensors.get("total")
            if parameters:
                w = parameters*2/(1024**3)
                record["estimated_fp16_inference_memory_gib"] = [round(w+3, 2), round(w+7, 2)]
                record["estimate_basis"] = "FP16 parameters plus an unmeasured 3–7 GiB allowance for activations, image processing, KV cache and framework. Not a measured peak; reserve OS/app memory separately. Quantized conversions require distinct hashes and validation."
                ram = machine.get("hw.memsize")
                if str(ram).isdigit():
                    usable = int(ram)/(1024**3)-4
                    record["local_memory_assessment"] = "not_feasible_unquantized_with_4GiB_OS_reserve" if w+3 > usable else "candidate_only_requires_measured_memory_and_backend_validation"
            record["metadata_status"] = "verified_public_metadata"
        except Exception as exc:
            record.update(metadata_status="unavailable", metadata_error_type=type(exc).__name__, metadata_error=str(exc), weight_files=[])
        record["local_weights"] = inspect_local_weights(model, record.get("weight_files", []))
        records.append(record)
    dump(out / "model_inventory.json", records)
    return machine, records
