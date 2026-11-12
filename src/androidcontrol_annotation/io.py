"""Small, explicit filesystem primitives; source and snapshots are append-only."""
from __future__ import annotations

import hashlib
import json
import os
from urllib.parse import urlparse
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import yaml


class IntegrityError(ValueError):
    pass


def now():
    return datetime.now(timezone.utc).isoformat()


def canonical_bytes(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for part in iter(lambda: f.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


def read_json(path, default=None):
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else default


def write_json(path, value, immutable=False):
    write_bytes(path, json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False).encode() + b"\n", immutable)


def write_bytes(path, value, immutable=False):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if immutable and p.exists():
        if p.read_bytes() != value:
            raise IntegrityError(f"Refusing to replace immutable source: {p}")
        return
    if immutable:
        with p.open("xb") as f:
            f.write(value)
    else:
        tmp = p.with_name(p.name + "." + uuid4().hex + ".tmp")
        tmp.write_bytes(value)
        os.replace(tmp, p)


def write_jsonl(path, values):
    write_bytes(path, b"".join(canonical_bytes(v) + b"\n" for v in values))


def read_jsonl(path):
    p = Path(path)
    return [json.loads(line) for line in p.read_text().splitlines() if line.strip()] if p.exists() else []


def unique_dir(root, prefix):
    p = Path(root) / (prefix + "-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ") + "-" + uuid4().hex[:6])
    p.mkdir(parents=True, exist_ok=False)
    return p


def confined(root, rel):
    p = (Path(root) / rel).resolve()
    if not p.is_relative_to(Path(root).resolve()):
        raise IntegrityError(f"Path escapes root: {rel}")
    return p


class Config:
    def __init__(self, path="config.yaml"):
        self.path = Path(path).resolve()
        if not self.path.exists():
            raise ValueError(f"Missing {self.path}; copy config.example.yaml to config.yaml")
        self.values = yaml.safe_load(self.path.read_text())
        allowed = {"data_root", "state_root", "checkpoints_root", "exports_root", "backups_root", "label_studio_url", "download_budget_mib", "candidate_seed", "max_states_per_episode", "pilot_size", "target_groups", "annotator_id", "test_fixture_runtime"}
        if not isinstance(self.values, dict) or set(self.values) - allowed:
            raise ValueError("Unknown config keys; credentials belong in environment or state/credentials.json")
        for key in ["download_budget_mib", "candidate_seed", "max_states_per_episode", "pilot_size", "target_groups"]:
            if type(self.values.get(key)) is not int or self.values[key] < (0 if key == "candidate_seed" else 1):
                raise ValueError(f"Config {key} must be a positive integer (seed may be 0)")
        url = urlparse(self.values["label_studio_url"])
        if url.scheme != "http" or url.hostname not in ["127.0.0.1", "localhost", "::1"] or url.username or url.password or url.query or url.fragment:
            raise ValueError("Use a credential-free local http://loopback:port Label Studio URL")
        self.root = self.path.parent
        for key in ["data_root", "state_root", "checkpoints_root", "exports_root", "backups_root"]:
            setattr(self, key, (self.root / self.values[key]).resolve())
        self.media = self.data_root / "media"
        self.canonical = self.data_root / "canonical"
        self.raw = self.data_root / "raw"
        self.url = self.values["label_studio_url"].rstrip("/")
        for p in [self.raw, self.media, self.canonical, self.state_root, self.checkpoints_root, self.exports_root, self.backups_root, self.data_root / "quarantine"]:
            p.mkdir(parents=True, exist_ok=True)

    def state(self):
        return read_json(self.state_root / "projects.json", {"initial": {}, "reviews": {}})

    def save_state(self, state):
        write_json(self.state_root / "projects.json", state)

    def sources(self):
        return read_json(self.canonical / "source_manifest.json", {"manifest_version": "1.0.0", "episodes": [], "objects": []})

    def verify_manifest(self, manifest=None):
        m = manifest if manifest is not None else self.sources()
        if m.get("manifest_id") != digest({k: v for k, v in m.items() if k != "manifest_id"}):
            raise IntegrityError("source manifest hash mismatch")
        for item in m.get("artifacts", []):
            p = confined(self.data_root, item["path"])
            if not p.is_file() or file_hash(p) != item["sha256"]:
                raise IntegrityError(f"Source artifact hash mismatch: {p}")
        return m
