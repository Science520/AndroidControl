"""Synthetic lifecycle tests for the v4 fan-out adapter. CPU only: no GPU is touched, no holder, no real lease.
A fake lease directory and a file-driven fake nvidia-smi state stand in for v3; jobs are sleep/python one-liners.
Run:  python test_multi_child.py
"""
import hashlib, json, os, pathlib, signal, subprocess, sys, tempfile, time, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "v3"))
import lease as v3
U = [f"GPU-fake-{i}" for i in range(4)]
WRAP = r'''
import json, os, pathlib, sys, time
sys.path.insert(0, %r); sys.path.insert(0, %r)
import lease as v3, multi_child
d = pathlib.Path(os.environ["GUI_GPU_LEASE"])
while not (d / "child.json").exists(): time.sleep(0.02)
def fake():
    s = json.loads((d / "fake_gpu_state.json").read_text()); s["at"] = v3.now(); return s
sys.exit(multi_child.main([str(d / "spec_in.json")], gpu_state=fake))
''' % (str(HERE), str(HERE.parent / "v3"))


def idle(extra=()):
    return {"gpus": [{"index": i, "uuid": u, "memory_mib": 0, "utilization": 0} for i, u in enumerate(U)], "gpu_processes": list(extra)}


class Harness:
    def __init__(self, jobs, affected=U, state=None, tamper=False):
        self.tmp = tempfile.TemporaryDirectory(); self.d = pathlib.Path(self.tmp.name) / "lease"; self.d.mkdir()
        m = {"owner": v3.identity(os.getpid()), "affected_gpu_uuids": list(affected), "gpu_uuid": affected[0]}
        (self.d / "lease.json").write_text(json.dumps(m)); (self.d / "lease.sha256").write_text(hashlib.sha256((self.d / "lease.json").read_bytes()).hexdigest() + "\n")
        if tamper: (self.d / "lease.json").write_text(json.dumps({**m, "affected_gpu_uuids": U}))
        (self.d / "fake_gpu_state.json").write_text(json.dumps(state or idle())); (self.d / "spec_in.json").write_text(json.dumps({"jobs": jobs, "sample_seconds": 0.3}))
        env = {**os.environ, "GUI_GPU_LEASE": str(self.d), "MULTI_CHILD_FAST": "1", "MULTI_CHILD_GRACE": "2", "CUDA_VISIBLE_DEVICES": affected[0]}
        self.p = subprocess.Popen([sys.executable, "-c", WRAP], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        (self.d / "child.json").write_text(json.dumps(v3.identity(self.p.pid)))

    def set_state(self, s): (self.d / "fake_gpu_state.json").write_text(json.dumps(s))
    def wait(self, t=40): self.out = self.p.communicate(timeout=t)[0]; return self.p.returncode
    def result(self): return {j["name"]: j for j in json.loads((self.d / "multi_child/result.json").read_text())["jobs"]}
    def status(self):
        p = self.d / "multi_child/status.json"
        for _ in range(100):
            try: return {j["name"]: j for j in json.loads(p.read_text())["jobs"]}
            except (OSError, ValueError): time.sleep(0.05)
    def close(self):
        if self.p.poll() is None: self.p.kill(); self.p.wait()
        if self.p.stdout: self.p.stdout.close()
        self.tmp.cleanup()


def py(code): return [sys.executable, "-c", code]
def pid_alive(pid):
    try:
        s = pathlib.Path(f"/proc/{pid}/stat").read_text(); return s[s.rfind(")") + 2] != "Z"
    except OSError: return False
ENVDUMP = "import os,sys,time,pathlib; pathlib.Path(sys.argv[1]).write_text(os.environ['CUDA_VISIBLE_DEVICES']+'|'+str(time.time())); time.sleep(float(sys.argv[2])); pathlib.Path(sys.argv[1]+'.end').write_text(str(time.time()))"


class Tests(unittest.TestCase):
    def test_1_one_child_one_gpu(self):
        t = tempfile.mkdtemp(); h = Harness([{"name": "a", "gpu_index": 2, "argv": py(ENVDUMP) + [t + "/a", "0.3"]}])
        self.assertEqual(h.wait(), 0); r = h.result()["a"]
        self.assertEqual((r["state"], r["exit_code"], r["gpu_uuid"]), ("exited", 0, U[2])); self.assertEqual(pathlib.Path(t + "/a").read_text().split("|")[0], U[2]); h.close()

    def test_2_four_children_four_gpus_concurrent_and_isolated(self):
        t = tempfile.mkdtemp(); h = Harness([{"name": f"j{i}", "gpu_index": i, "argv": py(ENVDUMP) + [f"{t}/{i}", "1.5"]} for i in range(4)])
        self.assertEqual(h.wait(), 0); starts, ends = [], []
        for i in range(4):
            u, s = pathlib.Path(f"{t}/{i}").read_text().split("|"); self.assertEqual(u, U[i]); starts.append(float(s)); ends.append(float(pathlib.Path(f"{t}/{i}.end").read_text()))
        self.assertLess(max(starts), min(ends)); ids = [j["identity"]["pid"] for j in h.result().values()]; self.assertEqual(len(set(ids)), 4); h.close()

    def test_3_partial_failure_others_finish(self):
        t = tempfile.mkdtemp(); h = Harness([{"name": "bad", "gpu_index": 0, "argv": py("import sys; sys.exit(3)")}, {"name": "good", "gpu_index": 1, "argv": py(ENVDUMP) + [t + "/g", "1.0"]}])
        self.assertEqual(h.wait(), 1); r = h.result(); self.assertEqual(r["bad"]["exit_code"], 3); self.assertEqual(r["good"]["exit_code"], 0); self.assertTrue(pathlib.Path(t + "/g.end").exists()); h.close()

    def test_4_timeout_kills_only_that_job(self):
        t = tempfile.mkdtemp(); h = Harness([{"name": "slow", "gpu_index": 0, "argv": py("import time; time.sleep(60)"), "timeout_seconds": 1}, {"name": "ok", "gpu_index": 1, "argv": py(ENVDUMP) + [t + "/o", "2.0"]}])
        self.assertEqual(h.wait(), 1); r = h.result(); self.assertTrue(r["slow"]["timed_out"]); self.assertNotEqual(r["slow"]["exit_code"], 0); self.assertEqual(r["ok"]["exit_code"], 0); self.assertFalse(pid_alive(r["slow"]["identity"]["pid"])); h.close()

    def test_5_queue_on_one_gpu_is_sequential(self):
        t = tempfile.mkdtemp(); h = Harness([{"name": "first", "gpu_index": 3, "argv": py(ENVDUMP) + [t + "/1", "0.8"]}, {"name": "second", "gpu_index": 3, "argv": py(ENVDUMP) + [t + "/2", "0.2"]}])
        self.assertEqual(h.wait(), 0); self.assertGreaterEqual(float(pathlib.Path(t + "/2").read_text().split("|")[1]), float(pathlib.Path(t + "/1.end").read_text())); h.close()

    def test_6_sigterm_from_lease_controller_removes_whole_groups(self):
        t = tempfile.mkdtemp(); code = "import subprocess,sys,time,pathlib; p=subprocess.Popen(['sleep','300']); pathlib.Path(sys.argv[1]).write_text(str(p.pid)); time.sleep(300)"
        h = Harness([{"name": f"j{i}", "gpu_index": i, "argv": py(code) + [f"{t}/{i}"]} for i in range(3)] + [{"name": "queued", "gpu_index": 0, "argv": py("pass")}])
        for _ in range(100):
            if all(pathlib.Path(f"{t}/{i}").exists() for i in range(3)): break
            time.sleep(0.1)
        grand = [int(pathlib.Path(f"{t}/{i}").read_text()) for i in range(3)]; h.p.send_signal(signal.SIGTERM); self.assertEqual(h.wait(), 1); r = h.result()
        self.assertFalse(any(pid_alive(g) for g in grand)); self.assertFalse(any(pid_alive(r[f"j{i}"]["identity"]["pid"]) for i in range(3))); self.assertEqual(r["queued"]["state"], "cancelled")
        self.assertTrue(json.loads((h.d / "multi_child/result.json").read_text())["all_process_groups_gone"]); h.close()

    def test_6b_sighup_when_terminal_closes_is_graceful(self):
        h = Harness([{"name": f"j{i}", "gpu_index": i, "argv": py("import time; time.sleep(300)")} for i in range(2)])
        for _ in range(100):
            s = h.status()
            if s and all(j["state"] == "running" for j in s.values()): break
            time.sleep(0.1)
        h.p.send_signal(signal.SIGHUP); self.assertEqual(h.wait(), 1); r = h.result()
        self.assertFalse(any(pid_alive(j["identity"]["pid"]) for j in r.values())); self.assertTrue(all("termination signal" in j["violation"] for j in r.values())); h.close()

    def test_7_adapter_crash_children_die(self):
        h = Harness([{"name": f"j{i}", "gpu_index": i, "argv": py("import time; time.sleep(300)")} for i in range(4)])
        for _ in range(100):
            s = h.status()
            if s and all(j["state"] == "running" for j in s.values()): break
            time.sleep(0.1)
        pids = [j["identity"]["pid"] for j in h.status().values()]; self.assertTrue(all(pid_alive(p) for p in pids)); h.p.kill(); h.p.wait()
        for _ in range(100):
            if not any(pid_alive(p) for p in pids): break
            time.sleep(0.1)
        self.assertFalse(any(pid_alive(p) for p in pids)); h.close()

    def test_8_foreign_process_never_signalled_and_gpu_refused(self):
        foreign = subprocess.Popen(["sleep", "300"]); t = tempfile.mkdtemp()  # stands in for a genuine (e.g. Pancancer) job
        st = idle([{"gpu_uuid": U[2], "pid": foreign.pid, "memory_mib": "9000"}]); st["gpus"][2].update(memory_mib=9000, utilization=97)
        h = Harness([{"name": "on_busy_gpu", "gpu_index": 2, "argv": py(ENVDUMP) + [t + "/b", "0.1"]}, {"name": "on_free_gpu", "gpu_index": 1, "argv": py(ENVDUMP) + [t + "/f", "0.5"]}], state=st)
        self.assertEqual(h.wait(), 1); r = h.result(); self.assertEqual(r["on_busy_gpu"]["state"], "refused"); self.assertIsNone(r["on_busy_gpu"]["identity"]); self.assertFalse(pathlib.Path(t + "/b").exists())
        self.assertEqual(r["on_free_gpu"]["exit_code"], 0); self.assertTrue(pid_alive(foreign.pid)); foreign.kill(); foreign.wait(); h.close()

    def test_9_gpu_outside_lease_refused(self):
        h = Harness([{"name": "a", "gpu_index": 3, "argv": py("pass")}], affected=U[:2]); self.assertNotEqual(h.wait(), 0); self.assertIn("not covered by this lease", h.out); self.assertFalse((h.d / "multi_child/a.identity.json").exists()); h.close()

    def test_10_memory_budget_violation_stops_only_that_job(self):
        t = tempfile.mkdtemp(); h = Harness([{"name": "hog", "gpu_index": 0, "argv": py("import time; time.sleep(60)"), "memory_gib": 10}, {"name": "ok", "gpu_index": 1, "argv": py(ENVDUMP) + [t + "/o", "2.5"], "memory_gib": 10}])
        for _ in range(100):
            s = h.status()
            if s and s["hog"]["state"] == "running": break
            time.sleep(0.1)
        st = idle([{"gpu_uuid": U[0], "pid": 1, "memory_mib": "50000"}, {"gpu_uuid": U[1], "pid": 2, "memory_mib": "900"}]); st["gpus"][0]["memory_mib"] = 50000; st["gpus"][1]["memory_mib"] = 900; h.set_state(st)
        self.assertEqual(h.wait(), 1); r = h.result(); self.assertIn("memory budget", r["hog"]["violation"]); self.assertEqual(r["ok"]["exit_code"], 0); self.assertIsNone(r["ok"]["violation"]); h.close()

    def test_11_tampered_manifest_refused(self):
        h = Harness([{"name": "a", "gpu_index": 0, "argv": py("pass")}], affected=U[:1], tamper=True); self.assertNotEqual(h.wait(), 0); self.assertIn("mutated", h.out); h.close()

    def test_12_stray_process_on_unassigned_leased_gpu_stops_our_jobs(self):
        h = Harness([{"name": "a", "gpu_index": 0, "argv": py("import time; time.sleep(60)")}])
        for _ in range(100):
            s = h.status()
            if s and s["a"]["state"] == "running": break
            time.sleep(0.1)
        st = idle([{"gpu_uuid": U[0], "pid": 1, "memory_mib": "900"}, {"gpu_uuid": U[3], "pid": 7, "memory_mib": "700"}]); h.set_state(st)
        self.assertEqual(h.wait(), 1); self.assertIn("unassigned compute process", h.result()["a"]["violation"]); h.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
