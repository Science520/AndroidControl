from __future__ import annotations

import json
import os
import secrets
import signal
import subprocess
import sys
import time
from importlib.resources import files
from pathlib import Path
from urllib.parse import urlparse

import requests
from label_studio_sdk import LabelStudio

from .io import IntegrityError, digest, now, read_json, read_jsonl, write_json
from .prepare import task_data


def credentials(cfg):
    p = cfg.state_root / "credentials.json"
    c = read_json(p)
    if c is None:
        c = {"username": os.environ.get("LABEL_STUDIO_USERNAME", "annotator@localhost.local"),
             "password": os.environ.get("LABEL_STUDIO_PASSWORD") or secrets.token_urlsafe(24),
             "api_key": os.environ.get("LABEL_STUDIO_API_KEY") or secrets.token_hex(20)}
        write_json(p, c, immutable=True)
        p.chmod(0o600)
    return c


def api(cfg):
    key = os.environ.get("LABEL_STUDIO_API_KEY") or credentials(cfg)["api_key"]
    return LabelStudio(base_url=cfg.url, api_key=key, timeout=60)


def rest(cfg, method, path, **kwargs):
    # Public REST API used for native snapshots and drafts, not database internals.
    key = os.environ.get("LABEL_STUDIO_API_KEY") or credentials(cfg)["api_key"]
    header = {"Authorization": "Token " + key} if "." not in key else {"Authorization": "Bearer " + key}
    if "." in key:
        r = requests.post(cfg.url + "/api/token/refresh", json={"refresh": key}, timeout=30)
        r.raise_for_status()
        header = {"Authorization": "Bearer " + r.json()["access"]}
    response = requests.request(method, cfg.url + path, headers=header, timeout=60, **kwargs)
    if not response.ok:
        raise ValueError(f"Label Studio API {method} {path}: HTTP {response.status_code}: {response.text[:600]}")
    return response.json() if response.content else None


def start(cfg, detach=False):
    parsed = urlparse(cfg.url)
    if parsed.hostname not in ["127.0.0.1", "localhost", "::1"]:
        raise ValueError("start only supports loopback; configure/connect an external service separately")
    try:
        if requests.get(cfg.url + "/health", timeout=2).ok:
            return {"url": cfg.url, "state": "already_running"}
    except requests.RequestException:
        pass
    c = credentials(cfg)
    env = os.environ.copy()
    env.update({"DEBUG": "false", "LABEL_STUDIO_BASE_DATA_DIR": str(cfg.state_root / "label-studio"),
                "LABEL_STUDIO_DJANGO_DB": "sqlite", "LABEL_STUDIO_DATABASE_NAME": str(cfg.state_root / "label-studio/label_studio.sqlite3"),
                "LABEL_STUDIO_LOCAL_FILES_SERVING_ENABLED": "true", "LABEL_STUDIO_LOCAL_FILES_DOCUMENT_ROOT": str(cfg.media),
                "LABEL_STUDIO_USERNAME": c["username"], "LABEL_STUDIO_PASSWORD": c["password"], "LABEL_STUDIO_USER_TOKEN": c["api_key"],
                "LABEL_STUDIO_COLLECT_ANALYTICS": "false", "LABEL_STUDIO_DISABLE_SIGNUP_WITHOUT_LINK": "true",
                "LABEL_STUDIO_LATEST_VERSION_CHECK": "false", "SENTRY_DSN": "", "LABEL_STUDIO_HOST": os.environ.get("LABEL_STUDIO_HOST", cfg.url)})
    cmd = [str(Path(sys.executable).parent / "label-studio"), "start", "--no-browser", "--internal-host", parsed.hostname,
           "--port", str(parsed.port or 8080), "--enable-legacy-api-token", "--log-level", "WARNING"]
    if not detach:
        os.execve(cmd[0], cmd, env)
    log_path = cfg.state_root / "label-studio.log"
    with log_path.open("ab") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=log, env=env, start_new_session=True)
    write_json(cfg.state_root / "server.json", {"pid": proc.pid, "started_at": now(), "url": cfg.url})
    for _ in range(55):
        if proc.poll() is not None:
            raise ValueError(f"Label Studio exited {proc.returncode}; see {log_path}")
        try:
            if requests.get(cfg.url + "/health", timeout=1).ok:
                return {"url": cfg.url, "pid": proc.pid, "credentials_file": str(cfg.state_root / "credentials.json")}
        except requests.RequestException:
            pass
        time.sleep(1)
    return {"url": cfg.url, "state": "starting", "log": str(log_path)}


def stop(cfg):
    state = read_json(cfg.state_root / "server.json")
    if not state:
        raise ValueError("No managed server PID. Stop a foreground server with Ctrl-C.")
    pid = state["pid"]
    command = subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True).stdout
    if "label-studio" not in command:
        raise ValueError("Saved PID is not a Label Studio process; refusing to signal")
    os.kill(pid, signal.SIGTERM)
    return {"stopped_pid": pid}


def form(review=False):
    return files("androidcontrol_annotation.resources").joinpath("review.xml" if review else "initial.xml").read_text()


def ensure_storage(cfg, project_id):
    # 1.23.2 checks a LocalFilesImportStorage permission in addition to the env flag.
    # Register the image directory, but never sync it (one task must remain one group).
    client = api(cfg)
    image_dir = cfg.media / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    existing = client.import_storage.local.list(project=project_id)
    if not any(s.path == str(image_dir) for s in existing):
        client.import_storage.local.create(project=project_id, path=str(image_dir),
                                           title="AndroidControl media access · no sync", synchronizable=False,
                                           recursive_scan=False, use_blob_urls=True, regex_filter="(?!)")


def bootstrap(cfg, queue):
    state = cfg.state()
    client = api(cfg)
    if queue in state["initial"]:
        p = client.projects.get(state["initial"][queue]["project_id"])
        ensure_storage(cfg, p.id)
        return {"project_id": p.id, "url": f"{cfg.url}/projects/{p.id}/data", "existing": True}
    # Recover a crash after project creation but before saving the local map.
    title = "AndroidControl · " + queue
    matches = [p for p in client.projects.list() if p.title == title]
    if len(matches) > 1:
        raise IntegrityError("Multiple matching projects; resolve duplicate projects explicitly")
    p = matches[0] if matches else client.projects.create(title=title, label_config=form(), maximum_annotations=1,
                                                         description="人工单步点击分组；四指令；无模型调用。", show_skip_button=True, sampling="Sequential sampling")
    state["initial"][queue] = {"project_id": p.id, "tasks": {}}
    cfg.save_state(state)
    ensure_storage(cfg, p.id)
    return {"project_id": p.id, "url": f"{cfg.url}/projects/{p.id}/data"}


def native_tasks(cfg, project):
    # GET each task includes current user's saved drafts; export endpoint omits drafts in some versions.
    client = api(cfg)
    return [rest(cfg, "GET", f"/api/tasks/{task.id}/") for task in client.tasks.list(project=project, fields="all")]


def import_tasks(cfg, queue):
    cfg.verify_manifest()
    bootstrap(cfg, queue)
    state = cfg.state()
    mapping = state["initial"][queue]
    client = api(cfg)
    existing = {}
    for task in client.tasks.list(project=mapping["project_id"], fields="all"):
        gid = task.data.get("group_id")
        if gid in existing:
            raise IntegrityError("Duplicate group tasks in Label Studio: " + gid)
        existing[gid] = task
    created = 0
    for c in read_jsonl(cfg.canonical / "candidates.jsonl"):
        if c["queue"] != queue or c["exact_train_test_conflict"]:
            continue
        obs = read_json(cfg.canonical / "observations" / (c["group_id"] + ".json"))
        data = task_data(cfg, obs, c)
        gid = c["group_id"]
        if gid in existing:
            task = existing[gid]
            if task.data != data:
                raise IntegrityError("Existing task data has changed; refusing replacement: " + gid)
        else:
            task = client.tasks.create(project=mapping["project_id"], data=data)
            created += 1
        mapping["tasks"][gid] = task.id
        # Persist after each task; subsequent runs also recover by group_id from the API.
        cfg.save_state(state)
    return {"created": created, "total": len(mapping["tasks"]), "project_id": mapping["project_id"], "url": f"{cfg.url}/projects/{mapping['project_id']}/data"}


def browse_source(cfg, episode_id=None):
    """A separate Image/Text-only project makes non-click and final frames browsable."""
    from .prepare import observations
    cfg.verify_manifest()
    state, client = cfg.state(), api(cfg)
    title = "AndroidControl · 来源浏览（只读参考）"
    if "reference" not in state:
        matches = [p for p in client.projects.list() if p.title == title]
        if len(matches) > 1:
            raise IntegrityError("Multiple source reference projects")
        config = '''<View><Header value="源观测浏览 · 不进入四指令研究导出"/>
        <Text name="summary" value="$source_summary"/>
        <Text name="eligibility" value="$eligibility_display"/>
        <Image name="source_screen" value="$image" zoom="true" rotateControl="false" maxHeight="760"/>
        <Header value="原始步骤（最后一帧没有后续动作）"/><Text name="instruction" value="$instruction_display"/>
        <Header value="原动作，仅供参考"/><Text name="action" value="$action_original_display"/>
        <Collapse><Panel value="原 goal 与来源定位"><Text name="goal" value="$goal_original"/>
        <Text name="locator" value="$source_locator"/></Panel></Collapse></View>'''
        p = matches[0] if matches else client.projects.create(title=title, label_config=config, description="无标注控件的来源参考项目；不进入研究导出。")
        state["reference"] = {"project_id": p.id, "tasks": {}}
        cfg.save_state(state)
    meta = state["reference"]
    ensure_storage(cfg, meta["project_id"])
    existing = {}
    for t in client.tasks.list(project=meta["project_id"], fields="all"):
        gid = t.data.get("group_id")
        if gid in existing:
            raise IntegrityError("Duplicate source reference tasks")
        existing[gid] = t
    created = 0
    for obs in observations(cfg):
        if episode_id is not None and obs["source"]["episode_id"] != str(episode_id):
            continue
        data = task_data(cfg, obs, {"queue": "source_reference"})
        action = obs["normalized_action"]
        data["instruction_display"] = obs["source_reference"]["step_instruction_original"] or "最后一帧：无后续源指令/动作。"
        data["eligibility_display"] = ("最后一帧：保存来源，不补造 action。" if not action else
                                       ("源 click：是否纳入仍须 train、候选规则和人工检查。" if action["action_type"] == "click" else
                                        "源动作 " + action["action_type"] + "：暂未纳入首批 click 核心集。"))
        gid = obs["group_id"]
        if gid in existing:
            t = existing[gid]
            if t.data != data:
                raise IntegrityError("Source reference task data changed")
        else:
            t = client.tasks.create(project=meta["project_id"], data=data)
            created += 1
        meta["tasks"][gid] = t.id
        cfg.save_state(state)
    return {"created": created, "total": len(meta["tasks"]), "url": f"{cfg.url}/projects/{meta['project_id']}/data", "research_export": False}
