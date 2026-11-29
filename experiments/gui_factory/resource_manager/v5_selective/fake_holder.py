"""Test stand-in for the ECHO holder (CPU only): one supervisor, one worker per fake GPU, singleton lock, heartbeat file,
and - like the original - the whole service goes down if any worker exits. usage: fake_holder.py DIR [worker INDEX]"""
import fcntl, json, os, pathlib, signal, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "v3"))
import lease as v3
d = pathlib.Path(sys.argv[1])
if len(sys.argv) > 2:
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0)); n = 0
    while True:
        n += 1; (d / "ticks" / sys.argv[3]).write_text(str(n)); time.sleep(0.02)
lock = open(d / "holder_singleton.lock", "a"); fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
profile = json.loads((d / "holder.json").read_text()); (d / "ticks").mkdir(exist_ok=True); stop = [False]; workers = []
signal.signal(signal.SIGTERM, lambda *_: stop.__setitem__(0, True)); signal.signal(signal.SIGINT, lambda *_: stop.__setitem__(0, True))
for g in profile["gpus"]:
    p = subprocess.Popen([sys.executable, __file__, str(d), "worker", str(g["index"])]); c = d / "cuda" / str(g["index"]); c.mkdir(parents=True, exist_ok=True)
    (c / f"holder-{p.pid}").write_text(json.dumps({"identity": v3.identity(p.pid), "holder": True, "utilization": 88, "memory_mib": 536})); workers.append((g["index"], p))
while not stop[0] and all(p.poll() is None for _, p in workers):
    s = {"at": time.time(), "pid": os.getpid(), "gpus": [{"gpu": i, "worker_pid": p.pid, "utilization_percent": 88} for i, p in workers]}
    t = pathlib.Path(profile["status_path"] + ".tmp"); t.write_text(json.dumps(s)); t.replace(profile["status_path"]); time.sleep(0.2)
for _, p in workers:
    p.terminate()
time.sleep(0.5)
for _, p in workers:
    if p.poll() is None:
        p.kill()
