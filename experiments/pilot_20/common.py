"""Append-only experiment artifacts; no writes outside an explicit output path."""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


def utcnow():
    return datetime.now(timezone.utc).isoformat()


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def object_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def dump(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as f:
        json.dump(value, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")


def jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")


def load_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def table(path, rows, columns):
    columns = list(dict.fromkeys([*columns, *(key for row in rows for key in row)]))
    with Path(path).open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def new_run(root):
    path = Path(root) / ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ") + "-" + uuid4().hex[:6])
    path.mkdir(parents=True, exist_ok=False)
    return path.resolve()


def seal(root):
    root = Path(root)
    files = {str(p.relative_to(root)): sha256(p) for p in sorted(root.rglob("*")) if p.is_file() and p != root / "artifact_manifest.json"}
    manifest = {"format": "pilot-artifact-v2", "created_at": utcnow(), "files": files}
    manifest["artifact_id"] = object_hash(manifest)
    dump(Path(root) / "artifact_manifest.json", manifest)
    return manifest


def verify_seal(root):
    root = Path(root)
    manifest = json.loads((root / "artifact_manifest.json").read_text())
    if manifest["artifact_id"] != object_hash({k: v for k, v in manifest.items() if k != "artifact_id"}):
        raise ValueError("Artifact manifest hash mismatch")
    if manifest.get("format") == "pilot-artifact-v2":
        actual = {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file() and p != root / "artifact_manifest.json"}
        if actual != set(manifest["files"]):
            raise ValueError("Experiment artifact file set changed")
    for rel, expected in manifest["files"].items():
        p = (root / rel).resolve()
        if not p.is_relative_to(root.resolve()) or sha256(p) != expected:
            raise ValueError("Experiment artifact changed: " + rel)
    # The first run used a legacy manifest that omitted nested manifests from
    # the outer list. Verify each nested audit/dataset manifest as well.
    if not manifest.get("format"):
        for p in root.rglob("artifact_manifest.json"):
            if p != root / "artifact_manifest.json":
                verify_seal(p.parent)
    return manifest
