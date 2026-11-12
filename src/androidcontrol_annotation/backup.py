from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

import yaml

from .io import IntegrityError, digest, file_hash, now, read_json, unique_dir, write_json


def backup(cfg):
    cfg.verify_manifest()
    out = unique_dir(cfg.backups_root, "backup")
    out.chmod(0o700)
    db = cfg.state_root / "label-studio" / "label_studio.sqlite3"
    if not db.is_file():
        raise ValueError("No Label Studio SQLite database found; start the local service first")
    # Copy immutable assets and application state, excluding active SQLite files.
    for name, source in [("data", cfg.data_root), ("state", cfg.state_root), ("checkpoints", cfg.checkpoints_root), ("exports", cfg.exports_root)]:
        shutil.copytree(source, out / name, ignore=shutil.ignore_patterns("*.sqlite3", "*.sqlite3-wal", "*.sqlite3-shm", "*.log", "server.json", "cli.lock"))
    target = out / "state/label-studio/label_studio.sqlite3"
    # SQLite's online backup API makes a transaction-consistent copy, including WAL.
    with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as src, sqlite3.connect(target) as dest:
        src.backup(dest)
        if dest.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise IntegrityError("Backup database integrity check failed")
    settings = dict(cfg.values)
    settings.update(data_root="data", state_root="state", checkpoints_root="checkpoints", exports_root="exports", backups_root="backups")
    (out / "config.yaml").write_text(yaml.safe_dump(settings, allow_unicode=True))
    manifest = {"created_at": now(), "backup_format": "v1", "database_method": "sqlite_online_backup_api",
                "files": {str(p.relative_to(out)): file_hash(p) for p in sorted(out.rglob("*")) if p.is_file()}}
    manifest["backup_id"] = digest(manifest)
    write_json(out / "backup_manifest.json", manifest, immutable=True)
    return {"path": str(out), "backup_id": manifest["backup_id"], "restore": f"ac-annotate restore --backup '{out}' --destination /path/to/empty-restored-runtime"}


def restore(source, destination):
    source, dest = Path(source).resolve(), Path(destination).resolve()
    manifest = read_json(source / "backup_manifest.json")
    if not manifest or manifest["backup_id"] != digest({k: v for k, v in manifest.items() if k != "backup_id"}):
        raise IntegrityError("Backup manifest hash mismatch")
    for rel, sha in manifest["files"].items():
        p = (source / rel).resolve()
        if not p.is_relative_to(source) or not p.is_file() or file_hash(p) != sha:
            raise IntegrityError("Backup file hash mismatch: " + rel)
    if dest.exists() and any(dest.iterdir()):
        raise ValueError("Restore destination must be empty; nothing was overwritten")
    if dest.is_relative_to(source) or source.is_relative_to(dest):
        raise ValueError("Backup and restore paths must be independent")
    dest.mkdir(parents=True, exist_ok=True)
    dest.chmod(0o700)
    for name in ["data", "state", "checkpoints", "exports"]:
        shutil.copytree(source / name, dest / name)
    shutil.copy2(source / "config.yaml", dest / "config.yaml")
    # Absolute checkpoint paths are diagnostic only; review bindings are content-addressed.
    return {"path": str(dest), "config": str(dest / "config.yaml"), "note": "Use a free loopback port in restored config. Source assets and SQLite restored; credentials remain local."}
