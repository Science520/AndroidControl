"""Bounded GCS discovery/download and TensorFlow Example decoding without TensorFlow."""
from __future__ import annotations

import base64
import gzip
import hashlib
import io
import itertools
import json
import math
import os
import struct
from collections import Counter
from pathlib import Path
from urllib.parse import quote

import google_crc32c
import requests
from PIL import Image

from . import __version__
from .io import IntegrityError, digest, file_hash, now, read_json, unique_dir, write_bytes, write_json, write_jsonl

BUCKET = "gresearch"
PREFIX = "android_control/"
API = "https://storage.googleapis.com/storage/v1/b/gresearch/o"


def masked_crc(data):
    c = google_crc32c.value(data)
    return (((c >> 15) | (c << 17)) + 0xA282EAD8) & 0xFFFFFFFF


def records(stream):
    """Validate both TFRecord checksums. A truncated record is never yielded."""
    while True:
        header = stream.read(12)
        if not header:
            return
        if len(header) != 12:
            raise IntegrityError("Truncated TFRecord header")
        length, crc = struct.unpack("<QI", header)
        if crc != masked_crc(header[:8]) or length > 512 * 1024 * 1024:
            raise IntegrityError("Invalid TFRecord length/checksum")
        payload = stream.read(length)
        trailer = stream.read(4)
        if len(payload) != length or len(trailer) != 4:
            raise IntegrityError("Truncated TFRecord payload")
        if struct.unpack("<I", trailer)[0] != masked_crc(payload):
            raise IntegrityError("TFRecord payload checksum mismatch")
        yield payload


def frame(payload):
    size = struct.pack("<Q", len(payload))
    return size + struct.pack("<I", masked_crc(size)) + payload + struct.pack("<I", masked_crc(payload))


def iter_shard(path, limit):
    with Path(path).open("rb") as raw:
        magic = raw.read(2)
        raw.seek(0)
        if magic == b"\x1f\x8b":
            with gzip.GzipFile(fileobj=raw) as gz:
                yield from itertools.islice(records(gz), limit)
        else:
            yield from itertools.islice(records(raw), limit)


def discover(cfg):
    items, token = [], None
    while True:
        params = {"prefix": PREFIX, "maxResults": 1000}
        if token:
            params["pageToken"] = token
        r = requests.get(API, params=params, timeout=60)
        r.raise_for_status()
        body = r.json()
        items.extend(body.get("items", []))
        token = body.get("nextPageToken")
        if not token:
            break
    result = {"discovered_at": now(), "bucket": BUCKET, "objects": items}
    write_json(cfg.raw / "discovery.json", result)
    return result


def media_url(obj):
    return API + "/" + quote(obj["name"], safe="") + "?alt=media&generation=" + obj["generation"]


def verify_download(path, obj):
    md5 = hashlib.md5()
    crc = google_crc32c.Checksum()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            md5.update(chunk)
            crc.update(chunk)
    if Path(path).stat().st_size != int(obj["size"]):
        raise IntegrityError("GCS object size mismatch")
    for k, value in [("md5Hash", md5.digest()), ("crc32c", crc.digest())]:
        if obj.get(k) and base64.b64encode(value).decode() != obj[k]:
            raise IntegrityError(f"GCS {k} mismatch: {path}")


def fetch_full(cfg, obj):
    dest = cfg.raw / "objects" / obj["name"].split("/")[-1]
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        verify_download(dest, obj)
        return dest
    partial = dest.with_name(dest.name + ".part")
    stamp = partial.with_name(partial.name + ".json")
    if partial.exists() and read_json(stamp) != obj:
        raise IntegrityError("Resume object generation mismatch; retain old .part and use a fresh directory")
    write_json(stamp, obj)
    offset = partial.stat().st_size if partial.exists() else 0
    if offset < int(obj["size"]):
        headers = {"Range": f"bytes={offset}-"} if offset else {}
        with requests.get(media_url(obj), headers=headers, stream=True, timeout=(30, 90)) as response:
            response.raise_for_status()
            if offset and (response.status_code != 206 or not response.headers.get("Content-Range", "").startswith(f"bytes {offset}-")):
                raise IntegrityError("Server did not honor byte-resume; refusing to concatenate")
            with partial.open("ab" if offset else "wb") as f:
                for chunk in response.iter_content(1024 * 1024):
                    f.write(chunk)
    verify_download(partial, obj)
    os.rename(partial, dest)
    write_json(dest.with_name(dest.name + ".source.json"), {"source_uri": "gs://gresearch/" + obj["name"], "object": obj, "full_object_verified": True, "sha256": file_hash(dest)})
    return dest


class PrefixReader:
    def __init__(self, raw, dest, budget):
        self.raw, self.dest, self.budget, self.count = raw, dest, budget, 0

    def read(self, n=-1):
        if self.count >= self.budget:
            raise EOFError("download budget reached")
        n = min(n if n >= 0 else self.budget, self.budget - self.count)
        chunk = self.raw.read(n)
        self.dest.write(chunk)
        self.count += len(chunk)
        return chunk


def fetch_prefix(cfg, obj, episodes, budget):
    out = unique_dir(cfg.raw / "streams", "prefix")
    count, failure = 0, None
    with requests.get(media_url(obj), stream=True, timeout=(30, 90)) as response:
        response.raise_for_status()
        # No HTTP range: consume a gzip stream from its beginning, stopping on complete records.
        with (out / "original-prefix.gz.partial").open("xb") as prefix, (out / "sample.tfrecord").open("xb") as sample:
            reader = PrefixReader(response.raw, prefix, budget)
            try:
                with gzip.GzipFile(fileobj=reader) as gz:
                    for payload in itertools.islice(records(gz), episodes):
                        sample.write(frame(payload))
                        count += 1
            except Exception as exc:
                failure = type(exc).__name__ + ": " + str(exc)
    meta = {"source_uri": "gs://gresearch/" + obj["name"], "object": obj,
            "full_object_verified": False, "mode": "sequential_gzip_prefix",
            "record_start_index": 0, "complete_records": count, "downloaded_bytes": reader.count,
            "prefix_sha256": file_hash(out / "original-prefix.gz.partial"), "sha256": file_hash(out / "sample.tfrecord"),
            "prefix_path": str((out / "original-prefix.gz.partial").relative_to(cfg.data_root)),
            "stopped_reason": failure or "requested_episode_limit", "created_at": now()}
    write_json(out / "sample.tfrecord.source.json", meta, immutable=True)
    if not count:
        raise ValueError(f"No complete records; diagnostics preserved at {out}")
    return out / "sample.tfrecord", meta


def fetch(cfg, names, stream_episodes=0, budget_mib=None):
    discovery = read_json(cfg.raw / "discovery.json") or discover(cfg)
    by_name = {o["name"]: o for o in discovery["objects"]}
    names = [n.removeprefix("gs://gresearch/") for n in names]
    if not names:
        raise ValueError("Provide an exact --object name from discover; no implicit full download")
    if any(n not in by_name or not n.startswith(PREFIX + "android_control-") for n in names):
        raise ValueError("Shard not present in discovery; run discover and choose an exact shard name")
    budget = int((budget_mib or cfg.values["download_budget_mib"]) * 1024 * 1024)
    metadata = [o for o in discovery["objects"] if o["name"].endswith(".json")]
    required = sum(int(o["size"]) for o in metadata)
    if stream_episodes and len(names) != 1:
        raise ValueError("Stream one explicit object at a time")
    if not stream_episodes:
        required += sum(int(by_name[n]["size"]) for n in names)
    if required >= budget:
        raise ValueError(f"Requires {required / 1048576:.1f} MiB; --budget-mib / download_budget_mib={budget / 1048576:.1f} is too small")
    for obj in metadata:
        fetch_full(cfg, obj)
    if stream_episodes:
        return fetch_prefix(cfg, by_name[names[0]], stream_episodes, budget - required)
    return [(str(fetch_full(cfg, by_name[n])), by_name[n]) for n in names]


def decode(payload):
    from ._vendor.tensorflow.core.example.example_pb2 import Example
    ex = Example.FromString(payload)
    if not ex.features.feature:
        raise ValueError("Not a nonempty tf.train.Example")
    fields = {}
    types = {}
    for name, feature in ex.features.feature.items():
        kind = feature.WhichOneof("kind")
        if not kind:
            raise ValueError(f"Unset Feature: {name}")
        types[name] = kind
        fields[name] = list(getattr(feature, kind).value)
    return fields, types


def decode_text(value):
    return value.decode("utf-8") if isinstance(value, bytes) else str(value)


def split_info(cfg):
    mapping, raw = {}, {}
    for name in ["splits.json", "test_subsplits.json"]:
        path = cfg.raw / "objects" / name
        data = read_json(path)
        if data is None:
            continue
        if not isinstance(data, dict) or any(not isinstance(v, list) or any(type(x) is not int for x in v) for v in data.values()):
            raise ValueError(f"Unsupported real split format: {path}; expected mapping to integer episode lists")
        raw[name] = {"sha256": file_hash(path), "structure": {k: len(v) for k, v in data.items()}}
        for key, ids in data.items():
            for eid in ids:
                mapping.setdefault(str(eid), []).append(name + ":" + key)
    return mapping, raw


def normalize_action(raw, width, height):
    if not isinstance(raw, dict) or "action_type" not in raw:
        raise ValueError("Action is not an action_type dictionary")
    kind = raw["action_type"]
    result = {"action_type": kind, "raw": raw, "coordinate_unit": None}
    if kind in ["click", "long_press"]:
        x, y = raw.get("x"), raw.get("y")
        if any(type(z) not in [int, float] or not math.isfinite(z) for z in [x, y]) or not (0 <= x < width and 0 <= y < height):
            raise ValueError(f"Source {kind} coordinates out of PNG pixel bounds: {x},{y} / {width},{height}")
        result.update(x=x, y=y, coordinate_unit="original_png_pixels", conversion_version="identity-v1")
    elif kind == "scroll":
        if raw.get("direction") not in ["up", "down", "left", "right"]:
            raise ValueError("Invalid scroll direction")
        result["direction"] = raw["direction"]
    elif kind in ["open_app", "input_text"]:
        key = "app_name" if kind == "open_app" else "text"
        if not isinstance(raw.get(key), str):
            raise ValueError(f"Missing {key}")
        result[key] = raw[key]
    elif kind not in ["navigate_home", "navigate_back", "wait"]:
        result["unsupported_source_action"] = True
    return result


def inspect_source(cfg, path, limit):
    _, splits = split_info(cfg)
    report = {"source": str(path), "format": "tf.train.Example", "episodes": [], "split_files": splits}
    for i, payload in enumerate(iter_shard(path, limit)):
        fields, types = decode(payload)
        images = []
        for b in fields.get("screenshots", []):
            with Image.open(io.BytesIO(b)) as im:
                images.append(list(im.size))
        actions = [json.loads(decode_text(a)) for a in fields.get("actions", [])]
        points = [[a["x"], a["y"]] for a in actions if "x" in a and "y" in a]
        report["episodes"].append({"record_index": i, "episode_id": [decode_text(x) for x in fields.get("episode_id", [])],
                                   "features": {k: {"type": types[k], "length": len(v)} for k, v in fields.items()},
                                   "png_dimensions": images, "action_types": dict(Counter(a.get("action_type") for a in actions)),
                                   "coordinate_examples": points[:5], "alignment": {"screenshots": len(images), "actions": len(actions), "instructions": len(fields.get("step_instructions", []))}})
    write_json(cfg.canonical / "inspect_source.json", report)
    return report
