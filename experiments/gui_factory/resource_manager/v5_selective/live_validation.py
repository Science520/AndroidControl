"""Live validation of the v5 selective lease against the REAL ECHO holder. Five short leases; an independent observer
samples every second. usage: live_validation.py BASE_DIR   (run inside tmux, from the repository root)"""
import json, os, pathlib, signal, subprocess, sys, time
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[3]; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "v3"))
import lease as v3, holders as h3, selective as S
base = pathlib.Path(sys.argv[1]).resolve(); base.mkdir(parents=True, exist_ok=False); CTL = sys.executable; JPY = str(ROOT / "experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python")
B = S.Live(); profile = B.profile(); parent0 = h3.matching(profile)[0]; before = h3.inspect(profile, parent0); workers0 = {w["gpu"]: w["identity"] for w in before["workers"]}
obs = subprocess.Popen([CTL, str(HERE / "live_observer.py"), str(base / "observer.jsonl"), "1"]); time.sleep(5); summary = {"started": v3.now(), "holder_parent_before": parent0, "workers_before": workers0, "scenarios": []}
def job(name, seconds, code=0, **kw): return {"name": name, "argv": [JPY, str(HERE / "live_job.py"), str(seconds), str(code)], "cwd": str(ROOT), "env": {"OMP_NUM_THREADS": "2"}, "memory_gib": 8, "timeout_seconds": 300, **kw}
def lease(name, jobs, **spec):
    (base / f"{name}.spec.json").write_text(json.dumps({"jobs": jobs, "sample_seconds": 5, **spec}))
    return subprocess.Popen([CTL, str(HERE / "selective.py"), "run", "--directory", str(base / name), str(base / f"{name}.spec.json")], stdout=open(base / f"{name}.owner.log", "w"), stderr=subprocess.STDOUT)
def finish(name, reserved, t0, code, note=""):
    d = base / name; end = time.time() + 240
    while not (d / "restoration_report.json").exists() and time.time() < end: time.sleep(1)
    time.sleep(8); t1 = time.time(); rep = json.loads((d / "restoration_report.json").read_text()) if (d / "restoration_report.json").exists() else None
    ver = subprocess.run([CTL, str(HERE / "selective.py"), "verify", str(d)], capture_output=True, text=True)
    rows = [json.loads(l) for l in open(base / "observer.jsonl")]; rows = [r for r in rows if t0 <= r["t"] <= t1 and "gpus" in r]
    per = {}
    for g in range(4):
        xs = [r["gpus"][g] for r in rows]; stopped = sum(x["proc_state"] in ("T", "t") for x in xs)
        per[g] = {"samples": len(xs), "samples_worker_stopped": stopped, "worker_identity_constant": all(x["worker"] == workers0[g] for x in xs), "min_utilization": min(x["utilization"] for x in xs), "median_utilization": sorted(x["utilization"] for x in xs)[len(xs) // 2], "samples_below_50": sum(x["utilization"] < 50 for x in xs), "max_cuda_contexts": max(len(x["cuda_pids"]) for x in xs)}
    untouched_ok = all(per[g]["samples_worker_stopped"] == 0 and per[g]["worker_identity_constant"] and per[g]["min_utilization"] >= 1 and per[g]["median_utilization"] >= 70 and per[g]["max_cuda_contexts"] == 1 for g in range(4) if g not in reserved)
    res = json.loads((d / "result.json").read_text()) if (d / "result.json").exists() else None
    s = {"name": name, "note": note, "reserved_gpus": reserved, "owner_exit_code": code, "window_seconds": round(t1 - t0, 1), "restoration_verified": bool(rep and rep["verified"]), "restored_by": rep and rep["by"], "anomalies": rep and rep["anomalies"],
         "v3_strict_check_passed": rep and rep["v3_inspect_passed"], "verify_exit_code": ver.returncode, "jobs": res and [{k: j[k] for k in ("name", "state", "exit_code", "timed_out", "violation", "gpu_index", "runtime_seconds", "peak_gpu_memory_mib")} for j in res["jobs"]],
         "one_holder_parent_all_samples": all(r["holder_parents"] == [parent0] for r in rows), "max_heartbeat_age": max(r["heartbeat_age"] for r in rows), "per_gpu": per, "reserved_gpus_were_stopped": all(per[g]["samples_worker_stopped"] > 0 for g in reserved),
         "unallocated_gpus_never_stopped_and_computing": untouched_ok}
    summary["scenarios"].append(s); (base / "summary.json").write_text(json.dumps(summary, indent=1)); print(json.dumps({k: v for k, v in s.items() if k != "per_gpu"}), flush=True); time.sleep(10)
try:
    t = time.time(); p = lease("L1_one_gpu", [job("one", 25, gpu_index=3)], max_parallel=1); finish("L1_one_gpu", [3], t, p.wait(), "one GPU allocated, three holders must stay alive")
    t = time.time(); p = lease("L2_two_gpus", [job("a", 25), job("b", 25)], max_parallel=2, allowed_gpu_indices=[0, 1]); finish("L2_two_gpus", [0, 1], t, p.wait(), "two GPUs allocated, two holders must stay alive")
    t = time.time(); p = lease("L3_job_failure", [job("bad", 10, 3, gpu_index=2), job("dep", 5, after=["bad"])], max_parallel=1); finish("L3_job_failure", [2], t, p.wait(), "job exits 3; dependent job must be cancelled")
    t = time.time(); p = lease("L4_timeout", [job("slow", 600, gpu_index=1, timeout_seconds=40)], max_parallel=1); finish("L4_timeout", [1], t, p.wait(), "job exceeds its 40 s limit")
    t = time.time(); p = lease("L5_owner_killed", [job("long", 600, gpu_index=0)], max_parallel=1); d = base / "L5_owner_killed"
    while not (d / "jobs/long.started.json").exists(): time.sleep(1)
    time.sleep(8); os.kill(p.pid, signal.SIGKILL); finish("L5_owner_killed", [0], t, p.wait(), "owner killed with SIGKILL while the job runs; the watchdog must restore")
finally:
    obs.terminate(); obs.wait(); after = h3.inspect(profile, h3.matching(profile)[0])
    summary.update(finished=v3.now(), holder_parent_after=after["parent"], holder_parent_unchanged=after["parent"] == parent0, workers_unchanged={w["gpu"]: w["identity"] for w in after["workers"]} == workers0, v3_strict_inspect_after="passed",
                   all_passed=len(summary["scenarios"]) == 5 and all(s["restoration_verified"] and s["verify_exit_code"] == 0 and s["reserved_gpus_were_stopped"] and s["unallocated_gpus_never_stopped_and_computing"] and s["one_holder_parent_all_samples"] for s in summary["scenarios"]))
    (base / "summary.json").write_text(json.dumps(summary, indent=1)); print("ALL PASSED" if summary["all_passed"] else "NOT ALL PASSED", flush=True)
