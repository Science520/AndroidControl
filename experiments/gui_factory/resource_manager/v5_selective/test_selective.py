"""Synthetic lifecycle tests for the v5 selective per-GPU lease. CPU only: no GPU, no nvidia-smi, no real holder.
A fake holder (fake_holder.py: supervisor + one worker per fake GPU, same failure behaviour as the original) and
file-declared CUDA contexts stand in for the real ones; the controller under test is the real selective.py, run as a
subprocess exactly as in production. An observer thread samples every worker's process state every 10 ms, so
"the worker on an unallocated GPU was never stopped" is checked continuously, not only at the end.
Run:  python test_selective.py -v
"""
import json, os, pathlib, signal, subprocess, sys, tempfile, threading, time, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "v3"))
import lease as v3
import holders as h3
import selective as S


def state(pid):
    return S.proc_state(pid)


class H:
    def __init__(self, n=4):
        self.tmp = tempfile.TemporaryDirectory(); self.f = pathlib.Path(self.tmp.name) / "fake"; (self.f / "cuda").mkdir(parents=True)
        self.profile = {"argv": [sys.executable, str(HERE / "fake_holder.py"), str(self.f)], "cwd": str(self.f), "status_path": str(self.f / "status.json"), "script_sha256": "fake",
                        "gpus": [{"index": i, "uuid": f"GPU-fake-{i}"} for i in range(n)]}
        (self.f / "holder.json").write_text(json.dumps(self.profile))
        self.env = {**os.environ, "SELECTIVE_FAKE_DIR": str(self.f), "SELECTIVE_FAST": "1", "SELECTIVE_GRACE": "2"}
        self.holder = subprocess.Popen(self.profile["argv"], cwd=str(self.f), start_new_session=True); self.extra = []
        for _ in range(200):
            hb = S.heartbeat(self.profile)
            if hb and len(hb["gpus"]) == n and time.time() - hb["at"] < 1: break
            time.sleep(0.05)
        self.parent = v3.identity(self.holder.pid); self.workers = {r["gpu"]: v3.identity(r["worker_pid"]) for r in hb["gpus"]}
        self.seen = {g: set() for g in self.workers}; self.stop_times = {g: [] for g in self.workers}; self._run = True
        self.obs = threading.Thread(target=self._observe, daemon=True); self.obs.start(); self.B = S.Fake(self.f)

    def _observe(self):
        last = {g: None for g in self.workers}
        while self._run:
            for g, w in self.workers.items():
                s = state(w["pid"]) if v3.alive(w) else "gone"; self.seen[g].add(s)
                if s != last[g]:
                    self.stop_times[g].append((time.time(), s)); last[g] = s
            time.sleep(0.01)

    def job(self, name, seconds, code=0, **kw):
        return {"name": name, "argv": [sys.executable, str(HERE / "fake_job.py"), str(self.f), str(seconds), str(code)], "timeout_seconds": 30, **kw}

    def lease(self, jobs, name="lease", **spec):
        p = self.f / f"{name}.spec.json"; p.write_text(json.dumps({"jobs": jobs, "sample_seconds": 0.2, **spec})); self.d = self.f / name
        return subprocess.Popen([sys.executable, str(HERE / "selective.py"), "run", "--directory", str(self.d), str(p)], env=self.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def cli(self, mode, d=None):
        return subprocess.run([sys.executable, str(HERE / "selective.py"), mode, str(d or self.d)], env=self.env, capture_output=True, text=True, timeout=60)

    def foreign(self, gpu):
        p = subprocess.Popen(["sleep", "120"], start_new_session=True); self.extra.append(p)
        (self.f / "cuda" / str(gpu) / f"foreign-{p.pid}").write_text(json.dumps({"identity": v3.identity(p.pid), "utilization": 40, "memory_mib": 3000})); return p

    def wait_file(self, path, t=15):
        end = time.time() + t
        while time.time() < end:
            if pathlib.Path(path).exists(): return True
            time.sleep(0.02)
        return False

    def j(self, name): return json.loads((self.d / name).read_text())
    def result(self): return {x["name"]: x for x in self.j("result.json")["jobs"]}
    def intents(self): return sorted(f.name for f in self.d.glob("gpu-*-intent-*.json"))
    def receipts(self): return [json.loads(f.read_text()) for f in sorted(self.d.glob("gpu-*-resumed-*.json"))]
    def events(self): return [json.loads(l) for l in (self.d / "events.jsonl").read_text().splitlines()]
    def monitor(self): return [json.loads(l) for l in (self.d / "monitor.jsonl").read_text().splitlines()]
    def ever_stopped(self): return sorted(g for g, s in self.seen.items() if "T" in s or "t" in s)
    def holders_now(self): return h3.matching(self.profile)

    def healthy(self):
        """exactly one holder parent, the original one, with its four original workers all running"""
        time.sleep(0.3); hb = S.heartbeat(self.profile); found = self.holders_now()
        return len(found) == 1 and found[0] == self.parent and {r["gpu"]: v3.identity(r["worker_pid"]) for r in hb["gpus"]} == self.workers and all(state(w["pid"]) not in ("T", "t", None) for w in self.workers.values())

    def close(self):
        self._run = False; self.obs.join(timeout=2)
        for p in self.extra:
            if p.poll() is None: p.kill(); p.wait()
        for ident in self.holders_now():
            for w in S.heartbeat(self.profile)["gpus"]:
                try: os.kill(w["worker_pid"], signal.SIGCONT)
                except OSError: pass
            os.kill(ident["pid"], signal.SIGTERM)
        try: self.holder.wait(timeout=5)
        except subprocess.TimeoutExpired: self.holder.kill()
        time.sleep(0.2); self.tmp.cleanup()


class Tests(unittest.TestCase):
    def setUp(self): self.h = H()
    def tearDown(self): self.h.close()

    def finish(self, p, t=60):
        out = p.communicate(timeout=t)[0]; self.out = out; return p.returncode

    # ---- 2, 4: one GPU allocated, three holders continuously alive, normal completion
    def test_01_one_gpu_normal_completion(self):
        h = self.h; code = self.finish(h.lease([h.job("a", 0.8, gpu_index=2)], max_parallel=1))
        self.assertEqual(code, 0, self.out); self.assertEqual(h.ever_stopped(), [2]); self.assertTrue(h.healthy())
        r = h.j("restoration_report.json"); self.assertTrue(r["verified"]); self.assertEqual(r["gpus_ever_reserved"], [2]); self.assertEqual(r["gpus_never_reserved"], [0, 1, 3])
        self.assertEqual((r["suspension_intents"], r["verified_resume_receipts"], r["outstanding_suspensions"]), (1, 1, 0)); self.assertTrue(r["holder_parent_unchanged"]); self.assertFalse(r["holder_relaunched"])
        self.assertEqual(h.result()["a"]["exit_code"], 0); self.assertEqual((h.f / "ran-a").read_text(), f"GPU-fake-2|{h.d}")
        self.assertEqual(json.loads((h.f / "allocations.json").read_text()), {})
        mon = [m for m in h.monitor() if "gpus" in m]; busy = [m for m in mon if m["gpus"][2]["lease_state"] == "reserved_for_research"]; self.assertTrue(busy)
        for m in mon:  # every GPU has an attributable owner in every sample; unallocated GPUs stay with the holder and keep computing
            for g in m["gpus"]:
                self.assertTrue(g["owner"].startswith("echo_holder") or g["owner"].startswith("research:"))
                if g["index"] != 2:
                    self.assertEqual((g["lease_state"], g["owner"], g["holder_worker"]["proc_state"] in ("R", "S")), ("holder_running", "echo_holder", True)); self.assertGreaterEqual(g["utilization"], 80)
        self.assertTrue(any(c["attributed_to"] == "research:a" for m in busy for c in m["gpus"][2]["cuda_processes"]))
        self.assertTrue(all(c["attributed_to"] != "unattributed" for m in mon for g in m["gpus"] for c in g["cuda_processes"]))
        self.assertEqual(mon[-1]["gpus"][2]["lease_state"], "restored")

    # ---- 3: two GPUs allocated, two holders continuously alive
    def test_02_two_gpus(self):
        h = self.h; code = self.finish(h.lease([h.job("a", 0.8), h.job("b", 0.8)], max_parallel=2, allowed_gpu_indices=[0, 1]))
        self.assertEqual(code, 0, self.out); self.assertEqual(h.ever_stopped(), [0, 1]); self.assertTrue(h.healthy())
        self.assertEqual(sorted((h.f / f"ran-{n}").read_text().split("|")[0] for n in "ab"), ["GPU-fake-0", "GPU-fake-1"]); self.assertEqual(h.j("restoration_report.json")["gpus_never_reserved"], [2, 3])

    # ---- dynamic behaviour: a GPU is given back as soon as nothing is ready for it, and handed over when something is
    def test_03_release_between_jobs_and_handover(self):
        h = self.h; jobs = [h.job("a", 0.4, gpu_index=0), h.job("c", 2.5, gpu_index=1), h.job("b", 0.4, gpu_index=0, after=["c"]), h.job("e", 0.4, gpu_index=1, after=["c"])]
        code = self.finish(h.lease(jobs, max_parallel=2)); self.assertEqual(code, 0, self.out); self.assertEqual(h.ever_stopped(), [0, 1]); self.assertTrue(h.healthy())
        ev = h.events(); self.assertEqual(len([e for e in ev if e["event"] == "worker_suspended" and e["gpu"] == 0]), 2)  # GPU 0: stopped for a, resumed while c ran, stopped again for b
        self.assertEqual(len([e for e in ev if e["event"] == "worker_suspended" and e["gpu"] == 1]), 1)  # GPU 1: c then e without giving the GPU back in between
        self.assertTrue(any(e["event"] == "gpu_handover" and e["gpu"] == 1 and e["next"] == "e" for e in ev))
        running_again = [t for t, s in h.stop_times[0] if s in ("R", "S")]; self.assertGreaterEqual(len(running_again), 3)  # start, after a, after b

    # ---- 5: job failure
    def test_04_job_failure(self):
        h = self.h; code = self.finish(h.lease([h.job("bad", 0.3, 3), h.job("dep", 0.3, after=["bad"])], max_parallel=1))
        self.assertEqual(code, 1, self.out); r = h.result(); self.assertEqual(r["bad"]["exit_code"], 3); self.assertEqual(r["dep"]["state"], "cancelled")
        self.assertTrue(h.healthy()); self.assertTrue(h.j("restoration_report.json")["verified"]); self.assertFalse((h.f / "ran-dep").exists())

    # ---- 6: timeout
    def test_05_timeout(self):
        h = self.h; t = time.time(); code = self.finish(h.lease([h.job("slow", 60, timeout_seconds=1)], max_parallel=1))
        self.assertEqual(code, 1, self.out); self.assertLess(time.time() - t, 25); r = h.result()["slow"]; self.assertTrue(r["timed_out"]); self.assertEqual(r["state"], "exited")
        self.assertTrue(h.healthy()); self.assertEqual(h.j("restoration_report.json")["outstanding_suspensions"], 0)

    # ---- 7, 8: the lease owner is killed outright; the watchdog restores
    def test_06_owner_killed_watchdog_recovers(self):
        h = self.h; p = h.lease([h.job("long", 60, gpu_index=1)], max_parallel=1); self.assertTrue(h.wait_file(h.f / "ran-long")); job = h.j("jobs/long.identity.json")
        self.assertEqual(state(h.workers[1]["pid"]), "T"); os.kill(p.pid, signal.SIGKILL); p.wait()
        self.assertTrue(h.wait_file(h.d / "restoration_report.json", 30)); r = h.j("restoration_report.json")
        self.assertEqual((r["verified"], r["by"], r["outstanding_suspensions"]), (True, "watchdog", 0)); self.assertFalse(v3.alive(job["identity"])); self.assertFalse(S.own_members(job["pgid"], h.d))
        self.assertTrue(h.healthy()); self.assertEqual(h.ever_stopped(), [1]); self.assertEqual([x["by"] for x in h.receipts()], ["watchdog"]); self.assertFalse((h.d / "released.json").exists())
        self.assertEqual(json.loads((h.f / "allocations.json").read_text()), {}); self.assertEqual(h.cli("verify").returncode, 0)

    # ---- 7: the owner is asked to stop (SIGTERM / closed terminal): it cleans up itself
    def test_07_owner_sigterm(self):
        h = self.h; p = h.lease([h.job("long", 60), h.job("never", 1, after=["long"])], max_parallel=1); self.assertTrue(h.wait_file(h.f / "ran-long")); p.send_signal(signal.SIGTERM)
        self.assertEqual(self.finish(p), 1); r = h.result(); self.assertEqual(r["never"]["state"], "cancelled"); self.assertIn("termination", r["long"]["violation"])
        self.assertTrue(h.healthy()); self.assertEqual(h.j("restoration_report.json")["by"], "owner")

    # ---- 9: repeated restoration is a no-op; no second holder, no second worker
    def test_08_repeated_restoration_no_duplicates(self):
        h = self.h; self.assertEqual(self.finish(h.lease([h.job("a", 0.3)], max_parallel=1)), 0); before = (h.intents(), len(h.receipts()), h.j("restoration_report.json")["at"])
        for _ in range(3):
            self.assertEqual(h.cli("restore").returncode, 0)
        self.assertEqual(h.cli("verify").returncode, 0); self.assertEqual((h.intents(), len(h.receipts()), h.j("restoration_report.json")["at"]), before)
        self.assertEqual(len(h.holders_now()), 1); self.assertTrue(h.healthy())
        kids = [int(x) for x in pathlib.Path(f"/proc/{h.parent['pid']}/task/{h.parent['pid']}/children").read_text().split()]; self.assertEqual(sorted(kids), sorted(w["pid"] for w in h.workers.values()))
        # resuming a worker that is already running changes nothing
        it = dict(gpu_index=0, gpu_uuid="GPU-fake-0", worker=h.workers[0], holder_cuda_pid=h.workers[0]["pid"], file="gpu-0-intent-manual.json")
        S.FAST = True; S.resume_worker(h.d, h.B, it, "test"); self.assertTrue(h.healthy())

    # ---- 10a: a foreign CUDA process on an unallocated GPU is never signalled and that GPU is never allocated
    def test_09_foreign_on_gpu_at_start(self):
        h = self.h; fp = h.foreign(0); code = self.finish(h.lease([h.job("a", 0.5), h.job("b", 0.5)], max_parallel=4))
        self.assertEqual(code, 0, self.out); self.assertIsNone(fp.poll()); self.assertEqual(h.ever_stopped(), [1, 2]); self.assertTrue(h.healthy())
        r = h.j("restoration_report.json"); self.assertTrue(r["verified"]); self.assertTrue(any("unattributed" in a for a in r["anomalies"]))
        self.assertTrue(all(m["gpus"][0]["lease_state"] == "foreign_workload" for m in h.monitor() if "gpus" in m))

    # ---- 10b: a foreign CUDA process appears on a reserved GPU: our job is stopped, the foreign process is untouched
    def test_10_foreign_appears_during_job(self):
        h = self.h; p = h.lease([h.job("long", 60, gpu_index=3)], max_parallel=1); self.assertTrue(h.wait_file(h.f / "ran-long")); fp = h.foreign(3)
        self.assertEqual(self.finish(p), 1); self.assertIsNone(fp.poll()); self.assertEqual(state(fp.pid), "S"); self.assertIn("more CUDA contexts", h.result()["long"]["violation"])
        self.assertTrue(h.healthy()); self.assertEqual(h.ever_stopped(), [3]); self.assertTrue(any("not signalled" in n for x in h.receipts() for n in x.get("notes", [])))

    # ---- 10c: a foreign CUDA process arrives on a GPU before we allocate it: the GPU is refused, its worker is never stopped
    def test_11_foreign_before_allocation(self):
        h = self.h; p = h.lease([h.job("a", 1.0, gpu_index=0), h.job("b", 0.3, gpu_index=1, after=["a"])], max_parallel=2, lease_timeout_seconds=4); self.assertTrue(h.wait_file(h.f / "ran-a")); fp = h.foreign(1)
        self.assertEqual(self.finish(p), 1); self.assertIsNone(fp.poll()); self.assertEqual(h.ever_stopped(), [0]); self.assertEqual(h.result()["b"]["state"], "cancelled"); self.assertFalse((h.f / "ran-b").exists()); self.assertTrue(h.healthy())

    # ---- conflicting leases
    def test_12_conflicting_leases_refused(self):
        h = self.h; p1 = h.lease([h.job("long", 3, gpu_index=0)], name="one", max_parallel=1); d1 = h.d; self.assertTrue(h.wait_file(h.f / "ran-long"))
        p2 = h.lease([h.job("x", 0.2)], name="two", max_parallel=1); out2 = p2.communicate(timeout=20)[0]; self.assertNotEqual(p2.returncode, 0); self.assertIn("BlockingIOError", out2); self.assertFalse((h.f / "ran-x").exists())
        h.d = d1; self.assertEqual(self.finish(p1), 0); self.assertEqual(h.ever_stopped(), [0])
        (h.f / "allocations.json").write_text(json.dumps({"GPU-fake-2": {"lease_id": "someone-else", "directory": "/x", "gpu_index": 2}}))  # a crashed lease that has not been restored yet
        p3 = h.lease([h.job("y", 0.2)], name="three", max_parallel=1); out3 = p3.communicate(timeout=20)[0]; self.assertNotEqual(p3.returncode, 0); self.assertIn("another selective lease", out3)
        self.assertFalse((h.f / "ran-y").exists()); self.assertEqual(h.ever_stopped(), [0]); self.assertTrue(h.healthy())

    # ---- the holder itself dies during the lease: exact relaunch, exactly one holder afterwards
    def test_13_holder_dies_during_lease(self):
        h = self.h; p = h.lease([h.job("long", 60, gpu_index=2)], max_parallel=1); self.assertTrue(h.wait_file(h.f / "ran-long")); os.kill(h.parent["pid"], signal.SIGTERM)
        self.assertEqual(self.finish(p), 1); r = h.j("restoration_report.json"); self.assertTrue(r["verified"]); self.assertTrue(r["holder_relaunched"]); self.assertFalse(r["holder_parent_unchanged"])
        found = h.holders_now(); self.assertEqual(len(found), 1); self.assertNotEqual(found[0], h.parent); hb = S.heartbeat(h.profile); self.assertEqual(len(hb["gpus"]), 4)
        self.assertTrue(all(state(x["worker_pid"]) in ("R", "S") for x in hb["gpus"])); self.assertTrue(all(not v3.alive(w) for w in h.workers.values()))

    # ---- signalling is identity-checked: a recycled PID or a process outside the lease is never touched
    def test_14_identity_guards(self):
        h = self.h; d = h.f / "guard"; d.mkdir(); victim = subprocess.Popen(["sleep", "60"], start_new_session=True); h.extra.append(victim); os.kill(victim.pid, signal.SIGSTOP); time.sleep(0.1)
        stale = dict(v3.identity(victim.pid), start_ticks=1); it = dict(gpu_index=0, gpu_uuid="GPU-fake-0", worker=stale, holder_cuda_pid=1, file="gpu-0-intent-x.json")
        with self.assertRaises(RuntimeError): S.resume_worker(d, h.B, it, "test")
        self.assertEqual(state(victim.pid), "T")  # not resumed: the record did not match the process
        mine = subprocess.Popen(["sleep", "60"], start_new_session=True, env={**os.environ, "GUI_GPU_LEASE": str(d)}); other = subprocess.Popen(["sleep", "60"], start_new_session=True, env={**os.environ, "GUI_GPU_LEASE": "/another/lease"})
        h.extra += [mine, other]; time.sleep(0.1); self.assertEqual(S.own_members(mine.pid, d), [mine.pid]); self.assertEqual(S.own_members(other.pid, d), [])
        S.signal_members(other.pid, d, signal.SIGKILL); time.sleep(0.2); self.assertIsNone(other.poll())


if __name__ == "__main__":
    unittest.main(verbosity=2)
