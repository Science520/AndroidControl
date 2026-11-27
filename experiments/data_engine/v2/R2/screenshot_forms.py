"""Before/after screenshots of the review form (headless Chromium, read-only viewing; nothing is submitted).
'Before' uses Project 11 task for candidate de2_001 (NOT task 198, which holds the reviewer's draft);
'after' uses the same candidate in Project 12, plus the Ok/PM example (de2_000) in Project 12.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]
cred = json.loads((ROOT / "experiments/remote_a100/runtime/review/state/credentials.json").read_text())
old = {t["data"]["task_key"]: t["id"] for t in json.loads((HERE / "preservation/project11_tasks_with_drafts.json").read_text())}
import requests
s = requests.Session(); s.trust_env = False; s.headers["Authorization"] = "Token " + cred["api_key"]
x = s.get("http://127.0.0.1:8080/api/tasks/", params={"project": 12, "page_size": 500}).json(); new = {t["data"]["task_key"]: t["id"] for t in x.get("tasks", x)}
shots = [("before_project11_de2_001.png", 11, old["de2_001"]), ("after_project12_de2_001.png", 12, new["de2_001"]), ("after_project12_example_ok_pm.png", 12, new["de2_000"])]
with sync_playwright() as p:
    b = p.chromium.launch(channel="chromium", args=["--no-sandbox", "--no-proxy-server"]); ctx = b.new_context(viewport={"width": 1500, "height": 9600})
    # Label Studio emits asset URLs for the reviewer tunnel port 8081, which is not listening on this host: serve them from 8080
    ctx.route("http://127.0.0.1:8081/**", lambda r: r.fulfill(response=r.fetch(url=r.request.url.replace(":8081/", ":8080/", 1)))); page = ctx.new_page()
    page.goto("http://127.0.0.1:8080/user/login/"); page.fill('input[name="email"]', cred["username"]); page.fill('input[name="password"]', cred["password"])
    page.click('button[type="submit"]'); page.wait_for_load_state("networkidle")
    for name, pid, tid in shots:
        page.goto(f"http://127.0.0.1:8080/projects/{pid}/data?task={tid}"); page.wait_for_load_state("networkidle"); page.wait_for_timeout(10000)
        page.screenshot(path=str(HERE / "screenshots" / name), full_page=True); print("saved", name, flush=True)
    b.close()
