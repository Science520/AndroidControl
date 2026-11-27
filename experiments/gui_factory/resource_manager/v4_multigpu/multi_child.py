"""v4 multi-GPU fan-out adapter. Runs AS THE SINGLE CHILD of an unmodified v3 lease.

The v3 controller (../v3/lease.py, not modified) suspends the registered ECHO holder on every GPU it occupies
(lease.json: affected_gpu_uuids), starts ONE child with one GPU visible, and restores the holder exactly once after
that child exits. This adapter is that child. It fans out to several jobs, one per affected GPU, so the suspended
GPUs are not left idle. Holder capture / suspension / restoration / watchdog stay entirely in v3.

Usage (from the repository root, inside tmux):
  python experiments/gui_factory/resource_manager/acquire_gpu_lease.py --directory LEASE --memory-gib N --timeout S -- \
      PYTHON experiments/gui_factory/resource_manager/v4_multigpu/multi_child.py SPEC.json

SPEC.json: {"jobs": [{"name": "a", "gpu_index": 1, "argv": [...], "cwd": ".", "env": {...}, "memory_gib": 30,
                      "timeout_seconds": 3600}, ...], "sample_seconds": 15}
  Several jobs may share a gpu_index: they run one after another on that GPU ("gpu queue").

Guarantees
  * a job only ever gets a GPU listed in the lease's affected_gpu_uuids, and sees only that one GPU
  * before a GPU is used it must be idle (<=64 MiB, no compute process); otherwise that queue is refused
  * every job is its own session/process group with PR_SET_PDEATHSIG, so it dies if this adapter dies
  * only process groups created here are ever signalled (TERM, then KILL after a grace period)
  * per-job identity, GPU UUID, exit status, timeout flag, peak memory are written to multi_child/ in the lease dir
  * memory above the job's budget, or a compute process on a GPU the job was not assigned, is recorded as a violation
    and the offending job (ours only) is terminated
  * the adapter exits only after every job process group is gone; exit code 0 only if every job exited 0
"""
import ctypes
import hashlib
import json
import os
import pathlib
import signal
import subprocess
import sys
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "v3"))
import lease as v3  # noqa: E402  (read-only use: identity, alive, gpu_state, eligible, write, now)

GRACE = float(os.environ.get("MULTI_CHILD_GRACE", 20))  # v3 waits 60 s for its child after SIGTERM


def _child_setup():
    os.setsid()
    ctypes.CDLL("libc.so.6", use_errno=True).prctl(1, signal.SIGTERM)  # PR_SET_PDEATHSIG


def group_alive(pgid):
    try:
        os.killpg(pgid, 0); return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


class Job:
    def __init__(self, spec, uuid, out):
        self.spec, self.uuid, self.out = spec, uuid, out
        self.name = spec["name"]; self.proc = None; self.ident = None; self.pgid = None
        self.state = "pending"; self.exit_code = None; self.timed_out = False; self.violation = None
        self.started = self.ended = None; self.peak_mib = 0; self.util = []

    def start(self):
        env = os.environ.copy(); env.update(self.spec.get("env", {}))
        env["CUDA_VISIBLE_DEVICES"] = self.uuid; env["GUI_GPU_LEASE_JOB"] = self.name
        self.log = open(self.out / f"{self.name}.log", "ab")
        self.proc = subprocess.Popen(self.spec["argv"], cwd=self.spec.get("cwd"), env=env, stdout=self.log, stderr=subprocess.STDOUT, preexec_fn=_child_setup)
        self.pgid = self.proc.pid; self.ident = v3.identity(self.proc.pid); self.started = time.time(); self.state = "running"
        v3.write(self.out / f"{self.name}.identity.json", {"at": v3.now(), "name": self.name, "identity": self.ident, "pgid": self.pgid, "gpu_uuid": self.uuid,
                                                          "gpu_index": self.spec["gpu_index"], "argv": self.spec["argv"]}, True)

    def stop(self, why):
        if self.state != "running":
            return
        self.violation = self.violation or why
        try:
            os.killpg(self.pgid, signal.SIGTERM)
        except ProcessLookupError:
            pass

    def reap(self):
        """returns True when the job and its whole process group are gone"""
        if self.state != "running":
            return self.state != "pending"
        code = self.proc.poll()
        if code is None:
            return False
        if group_alive(self.pgid):  # leader gone, stragglers remain: ours, so terminate them
            try:
                os.killpg(self.pgid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            if time.time() - (self.ended or time.time()) > GRACE:
                try:
                    os.killpg(self.pgid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            self.ended = self.ended or time.time()
            return False
        self.exit_code = code; self.ended = self.ended or time.time(); self.state = "exited"; self.log.close()
        return True

    def record(self):
        return {"name": self.name, "state": self.state, "exit_code": self.exit_code, "timed_out": self.timed_out, "violation": self.violation, "gpu_uuid": self.uuid,
                "gpu_index": self.spec["gpu_index"], "identity": self.ident, "pgid": self.pgid, "started": self.started, "ended": self.ended,
                "runtime_seconds": None if not self.started else round((self.ended or time.time()) - self.started, 1), "peak_gpu_memory_mib": self.peak_mib,
                "mean_gpu_utilization": round(sum(self.util) / len(self.util), 1) if self.util else None, "utilization_samples": len(self.util)}


def main(argv=None, gpu_state=None):
    argv = argv or sys.argv[1:]; gpu_state = gpu_state or v3.gpu_state
    d = pathlib.Path(os.environ["GUI_GPU_LEASE"]); b = (d / "lease.json").read_bytes()
    assert hashlib.sha256(b).hexdigest() == (d / "lease.sha256").read_text().strip(), "lease manifest mutated"
    m = json.loads(b)
    assert v3.alive(m["owner"]), "lease owner not alive"
    assert json.loads((d / "child.json").read_text()) == v3.identity(os.getpid()), "this process is not the registered lease child"
    spec = json.loads(pathlib.Path(argv[0]).read_text()); out = d / "multi_child"; out.mkdir(mode=0o700, exist_ok=False)
    v3.write(out / "spec.json", spec, True)
    state = gpu_state(); by_index = {g["index"]: g["uuid"] for g in state["gpus"]}
    names = [j["name"] for j in spec["jobs"]]; assert len(set(names)) == len(names), "duplicate job names"
    queues = {}
    for j in spec["jobs"]:
        u = by_index[j["gpu_index"]]
        assert u in m["affected_gpu_uuids"], f"GPU {j['gpu_index']} is not covered by this lease"
        queues.setdefault(u, []).append(Job(j, u, out))
    jobs = [j for q in queues.values() for j in q]; current = {}; stopping = threading.Event()

    def on_term(*_):
        stopping.set()
    signal.signal(signal.SIGTERM, on_term); signal.signal(signal.SIGINT, on_term); signal.signal(signal.SIGHUP, on_term)  # SIGHUP: the tmux pane closes when the lease owner dies
    samples = open(out / "gpu_samples.jsonl", "a"); refused = {}
    period = float(spec.get("sample_seconds", 15)); last = 0.0
    while True:
        state = None
        for u, q in queues.items():
            cur = current.get(u)
            if cur is not None and not cur.reap():
                continue
            current[u] = None
            if stopping.is_set() or u in refused:
                continue
            nxt = next((j for j in q if j.state == "pending"), None)
            if nxt is None:
                continue
            state = state or gpu_state()
            if not v3.eligible(state, u):  # foreign or leftover activity: never launch over it, never signal it
                if cur is not None and time.time() - (cur.ended or 0) < 60:
                    continue  # our previous job's CUDA context may still be releasing
                refused[u] = "GPU not idle before launch; queue refused, nothing signalled"
                for j in q:
                    if j.state == "pending":
                        j.state = "refused"; j.violation = refused[u]
                continue
            nxt.start(); current[u] = nxt
        running = [j for j in jobs if j.state == "running"]
        if stopping.is_set():
            for j in running:
                j.stop("lease child received termination signal")
            for j in jobs:
                if j.state == "pending":
                    j.state = "cancelled"
        if time.time() - last >= period and running:
            last = time.time(); state = gpu_state(); mine = {j.uuid: j for j in running}
            for g in state["gpus"]:
                j = mine.get(g["uuid"])
                if j:
                    j.peak_mib = max(j.peak_mib, g["memory_mib"]); j.util.append(g["utilization"])
                    if g["memory_mib"] > j.spec.get("memory_gib", 80) * 1024:
                        j.stop(f"memory budget exceeded: {g['memory_mib']} MiB")
                    if len([p for p in state["gpu_processes"] if p["gpu_uuid"] == g["uuid"]]) > 1 + int(j.spec.get("extra_gpu_processes", 0)):
                        j.stop("more compute processes on the assigned GPU than this job declared")
                elif g["uuid"] in m["affected_gpu_uuids"] and g["uuid"] not in refused and any(p["gpu_uuid"] == g["uuid"] for p in state["gpu_processes"]) and current.get(g["uuid"]) is None and \
                        all(time.time() - (x.ended or 0) > 60 for x in queues.get(g["uuid"], [])):
                    # a compute process on a leased GPU with no job of ours assigned: one of our jobs escaped its mask, or a foreign process arrived.
                    # We cannot tell which from here, so we stop OUR jobs only and record it.
                    for x in running:
                        x.stop(f"unassigned compute process observed on {g['uuid']}")
            samples.write(json.dumps({"at": v3.now(), "gpus": state["gpus"], "gpu_processes": state["gpu_processes"], "running": {j.name: j.uuid for j in running}}) + "\n"); samples.flush()
        for j in running:
            lim = j.spec.get("timeout_seconds")
            if lim and time.time() - j.started > lim and not j.timed_out:
                j.timed_out = True; j.stop("job timeout")
            if j.violation and j.proc.poll() is None and time.time() - j.started > 0 and getattr(j, "_term_at", None) is None:
                j._term_at = time.time()
            if getattr(j, "_term_at", None) and time.time() - j._term_at > GRACE and group_alive(j.pgid):
                try:
                    os.killpg(j.pgid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        v3.write(out / "status.json", {"at": v3.now(), "jobs": [j.record() for j in jobs], "refused_gpus": refused})
        if all(j.state in ("exited", "refused", "cancelled") for j in jobs):
            break
        time.sleep(0.2 if os.environ.get("MULTI_CHILD_FAST") else 1.0)
    ok = all(j.state == "exited" and j.exit_code == 0 and not j.violation for j in jobs)
    v3.write(out / "result.json", {"at": v3.now(), "all_jobs_succeeded": ok, "jobs": [j.record() for j in jobs], "refused_gpus": refused,
                                   "all_process_groups_gone": not any(j.pgid and group_alive(j.pgid) for j in jobs)}, True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
