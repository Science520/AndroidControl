"""Independent observer for live validation and production leases (read-only: /proc, the holder heartbeat, nvidia-smi).
Does not import the controller's state. usage: live_observer.py OUT.jsonl [PERIOD_SECONDS]   (stop with SIGTERM)"""
import json, pathlib, signal, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "v3"))
import lease as v3, holders as h3, selective as S
out = open(sys.argv[1], "a"); period = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0; B = S.Live(); profile = B.profile(); stop = [False]
signal.signal(signal.SIGTERM, lambda *_: stop.__setitem__(0, True)); signal.signal(signal.SIGINT, lambda *_: stop.__setitem__(0, True))
while not stop[0]:
    t = time.time()
    try:
        hb = S.heartbeat(profile) or {}; snap = B.snapshot(); found = h3.matching(profile)
        rows = [dict(gpu=r["gpu"], worker=v3.identity(r["worker_pid"]), proc_state=S.proc_state(r["worker_pid"]), utilization=next(g["utilization"] for g in snap["gpus"] if g["index"] == r["gpu"]),
                     memory_mib=next(g["memory_mib"] for g in snap["gpus"] if g["index"] == r["gpu"]), cuda_pids=[p["pid"] for p in snap["gpu_processes"] if p["gpu_uuid"] == next(g["uuid"] for g in snap["gpus"] if g["index"] == r["gpu"])]) for r in hb.get("gpus", [])]
        out.write(json.dumps(dict(t=t, at=v3.now(), holder_parents=found, heartbeat_age=round(t - hb.get("at", 0), 1), gpus=rows)) + "\n")
    except Exception as e:  # noqa: BLE001
        out.write(json.dumps(dict(t=t, at=v3.now(), error=repr(e))) + "\n")
    out.flush(); time.sleep(max(0.05, period - (time.time() - t)))
