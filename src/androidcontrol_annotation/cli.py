from __future__ import annotations

import argparse
import fcntl
import json
import sys
from importlib.metadata import version
from pathlib import Path

import requests

from . import __version__
from .io import Config, read_json, read_jsonl, write_json


def parser():
    p = argparse.ArgumentParser(prog="ac-annotate", description="AndroidControl 四指令人工标注工具；本地 Label Studio CE")
    p.add_argument("--config", default="config.yaml")
    sub = p.add_subparsers(dest="command", required=True)
    d = sub.add_parser("doctor", help="检查版本、目录、来源完整性和服务")
    d.add_argument("--offline", action="store_true")
    sub.add_parser("discover", help="只列官方对象、大小、版本和 checksum")
    f = sub.add_parser("fetch", help="明确选择对象，按预算下载或顺序读取完整记录")
    f.add_argument("--object", action="append", default=[])
    f.add_argument("--budget-mib", type=int)
    f.add_argument("--stream-episodes", type=int, default=0, help="顺序解压前缀，不是完整对象下载/校验")
    f.add_argument("--local-shard", type=Path, help="检查已有文件并记录本地 hash，不联网下载")
    for name in ["inspect-source", "prepare"]:
        s = sub.add_parser(name)
        s.add_argument("--local-shard", type=Path, required=True)
        s.add_argument("--max-episodes", type=int, default=40)
    s = sub.add_parser("start")
    s.add_argument("--detach", action="store_true")
    sub.add_parser("stop")
    sub.add_parser("login-info", help="显示凭据文件位置，不输出密码或 API key")
    b = sub.add_parser("browse-source", help="在无标注控件的来源项目中浏览所有动作及最后帧")
    b.add_argument("--episode-id")
    for name in ["bootstrap-project", "import"]:
        s = sub.add_parser(name)
        s.add_argument("--queue", choices=["protocol_pilot", "main_annotation"], default="protocol_pilot")
    sub.add_parser("checkpoint")
    s = sub.add_parser("make-review-tasks")
    s.add_argument("--checkpoint", type=Path, required=True)
    s.add_argument("--pilot", action="store_true", help="仅从含人工草稿确认记录的 checkpoint 创建 pilot 对比复核")
    s = sub.add_parser("prepare-draft-review", help="创建独立草稿确认工作副本，不写入原始项目")
    s.add_argument("--checkpoint", type=Path, required=True)
    s.add_argument("--proposals", type=Path, required=True)
    for command in ("advance-pilot-review", "finish-pilot-review", "reconcile-pilot-source-versions"):
        s = sub.add_parser(command, help="验证人工提交后制作 checkpoint；禁止自动决策")
        s.add_argument("--session", type=Path, required=True)
    for name in ["validate", "export-approved"]:
        s = sub.add_parser(name)
        s.add_argument("--checkpoint", type=Path, help="省略时从服务制作最新 checkpoint；指定时导出该固定时刻的版本")
        s.add_argument("--language", choices=["en", "zh"], default="en")
        s.add_argument("--exclude-pilot", action="store_true")
        if name == "validate":
            s.add_argument("--groups", type=Path, help="另校验已经导出的 groups JSONL")
    sub.add_parser("backup")
    s = sub.add_parser("restore")
    s.add_argument("--backup", type=Path, required=True)
    s.add_argument("--destination", type=Path, required=True)
    return p


def dispatch(cfg, a):
    if a.command == "reconcile-pilot-source-versions":
        from .source_reconciliation import prepare
        from .pilot_review import advance_pilot_review
        return advance_pilot_review(cfg, prepare(cfg, a.session))
    if a.command == "doctor":
        deps = {k: version(k) for k in ["label-studio", "label-studio-sdk", "protobuf", "Pillow", "google-crc32c"]}
        report = {"python": sys.version.split()[0], "tool": __version__, "dependencies": deps,
                  "data_root": str(cfg.data_root), "media_root": str(cfg.media), "url": cfg.url,
                  "credentials_file": str(cfg.state_root / "credentials.json"), "projects": cfg.state()}
        if cfg.sources().get("manifest_id"):
            cfg.verify_manifest()
            report["source_integrity"] = "verified"
        else:
            report["source_integrity"] = "no_imported_source"
        if not a.offline:
            from .service import api
            try:
                report["service_health"] = requests.get(cfg.url + "/health", timeout=3).status_code
                report["api_projects"] = len(list(api(cfg).projects.list()))
            except (requests.RequestException, OSError) as exc:
                report["service_health"] = str(type(exc).__name__) + "; use start"
        # Keep task ID mappings in state files, not a giant diagnostic dump.
        report["projects"] = {"initial": {k: {"project_id": v["project_id"], "tasks": len(v["tasks"])} for k, v in cfg.state()["initial"].items()}, "review_projects": len(cfg.state()["reviews"])}
        return report
    if a.command == "discover":
        from .sources import discover
        d = discover(cfg)
        return {"objects": [{"name": o["name"], "bytes": int(o["size"]), "mib": round(int(o["size"]) / 1048576, 2), "generation": o["generation"], "md5": o.get("md5Hash"), "crc32c": o.get("crc32c")} for o in d["objects"]], "downloaded_bytes": 0, "metadata_file": str(cfg.raw / "discovery.json")}
    if a.command == "fetch":
        from .sources import fetch
        from .prepare import source_meta
        if a.local_shard:
            return source_meta(a.local_shard)
        if a.stream_episodes < 0 or (a.budget_mib is not None and a.budget_mib <= 0):
            raise ValueError("Limits must be positive")
        return fetch(cfg, a.object, a.stream_episodes, a.budget_mib)
    if a.command in ["inspect-source", "prepare"]:
        if a.max_episodes <= 0:
            raise ValueError("max_episodes must be positive")
        if a.command == "inspect-source":
            from .sources import inspect_source
            return inspect_source(cfg, a.local_shard, a.max_episodes)
        from .prepare import prepare
        return prepare(cfg, a.local_shard, a.max_episodes)
    if a.command in ["start", "stop", "login-info", "bootstrap-project", "import", "browse-source"]:
        from .service import bootstrap, browse_source, credentials, import_tasks, start, stop
        if a.command == "start":
            return start(cfg, a.detach)
        if a.command == "stop":
            return stop(cfg)
        if a.command == "login-info":
            return {"username": credentials(cfg)["username"], "credentials_file": str(cfg.state_root / "credentials.json"), "url": cfg.url + "/user/login/"}
        if a.command == "browse-source":
            return browse_source(cfg, a.episode_id)
        return bootstrap(cfg, a.queue) if a.command == "bootstrap-project" else import_tasks(cfg, a.queue)
    if a.command in ["checkpoint", "make-review-tasks"]:
        from .workflow import checkpoint, make_review_tasks
        return {"path": str(checkpoint(cfg))} if a.command == "checkpoint" else make_review_tasks(cfg, a.checkpoint, pilot=a.pilot)
    if a.command in {"prepare-draft-review", "advance-pilot-review", "finish-pilot-review"}:
        from .pilot_review import prepare_draft_review, advance_pilot_review, finish_pilot_review
        if a.command == "prepare-draft-review":
            return prepare_draft_review(cfg, a.checkpoint, a.proposals)
        return (advance_pilot_review if a.command == "advance-pilot-review" else finish_pilot_review)(cfg, a.session)
    if a.command in ["validate", "export-approved"]:
        from .workflow import checkpoint
        from .exporter import collect, export_approved
        if a.command == "export-approved":
            return export_approved(cfg, a.checkpoint, a.language, a.exclude_pilot)
        if a.groups:
            from .annotations import validate_group
            cfg.verify_manifest()
            groups = read_jsonl(a.groups)
            for g in groups:
                validate_group(g)
                obs = read_json(cfg.canonical / "observations" / (g["group_id"] + ".json"))
                if not obs or obs["source"] != g["source"]:
                    raise ValueError("Group source differs from canonical provenance")
                p = cfg.data_root / g["source"]["image_relpath"]
                from .io import file_hash
                if file_hash(p) != g["source"]["image_sha256"]:
                    raise ValueError("Exported image checksum mismatch")
            return {"validated_groups": len(groups)}
        path = a.checkpoint or checkpoint(cfg)
        _, queue, report, _, _ = collect(cfg, path, a.language, a.exclude_pilot)
        write_json(cfg.state_root / "validation_report.json", {"qa": report, "issues": queue})
        return {"checkpoint": str(path), "qa": report, "report_path": str(cfg.state_root / "validation_report.json")}
    if a.command == "backup":
        from .backup import backup
        return backup(cfg)
    raise ValueError("Unknown command")


def main():
    a = parser().parse_args()
    try:
        if a.command == "restore":
            from .backup import restore
            result = restore(a.backup, a.destination)
        else:
            cfg = Config(a.config)
            # One local writer at a time; Label Studio itself is accessed only via its API.
            with (cfg.state_root / "cli.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                result = dispatch(cfg, a)
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    except Exception as exc:
        # Do not dump request headers, environment variables or credential-bearing objects.
        print(f"错误 [{type(exc).__name__}]: {exc}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
