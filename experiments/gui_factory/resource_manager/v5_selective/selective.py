"""v5: selective per-GPU research leases over the ORIGINAL, UNMODIFIED ECHO holder.

Why this exists
  The ECHO holder (ECHO/scripts/gpu_utilization_supplement.py) is one supervisor with one worker per GPU, a singleton
  lock and no subset mode; if any worker exits the supervisor tears all four down. v3 therefore stops the whole service
  for every lease, and the v4 adapter only fans jobs out inside such a whole-service lease. v5 never stops, restarts or
  replaces the service. To free ONE GPU it sends SIGSTOP to that GPU's worker (same process, same supervisor, same
  executable, arguments, environment, working directory, GPU assignment and duty controller) and SIGCONT to give the
  GPU back. Workers on GPUs that are not allocated are never signalled. No holder process is ever launched by v5 in
  normal operation, so duplicate workers cannot arise; the only launch path is the v3 exact-restore fallback, used
  solely when the holder itself has died.

Per-GPU states (status.json, monitor.jsonl)
  holder_running          original holder worker computing; never touched by this lease so far
  reserved_for_research   allocated to this lease: worker stopped, GPU given to one job of ours
  restored                was reserved; worker resumed and verified computing again
  foreign_workload        an unattributed CUDA process is on the GPU: never allocated, nothing signalled

Guarantees
  * only GPUs in the spec's allowed list are ever allocated, at most max_parallel at a time, one job per GPU
  * a durable intent record is written before every SIGSTOP; a receipt after every verified SIGCONT
  * signals go only to (a) a holder worker whose PID/start-time/boot identity matches the record, (b) processes that
    carry this lease's GUI_GPU_LEASE in their environment and sit in a process group this lease created
  * every job is its own session with PR_SET_PDEATHSIG; a detached watchdog finishes restoration if the owner dies
  * restoration is idempotent (SIGCONT of a running process is harmless) and serialised by a lock
  * a GPU-UUID allocation registry refuses a new lease while another lease still has anything allocated
  * the v3 factory lock is held for the lease's lifetime, so no v3/v4 whole-service lease can run concurrently

Usage (repository root, inside tmux)
  PY experiments/gui_factory/resource_manager/v5_selective/selective.py run --directory LEASE SPEC.json
  PY .../selective.py verify LEASE        PY .../selective.py restore LEASE

SPEC.json: {"allowed_gpu_indices": [0,1,2,3], "max_parallel": 4, "sample_seconds": 5,
            "jobs": [{"name": "a", "argv": [...], "cwd": ".", "env": {...}, "memory_gib": 40, "timeout_seconds": 3600,
                      "after": ["other_job"], "gpu_index": 2 (optional pin)}]}
"""
import argparse, contextlib, csv, fcntl, hashlib, json, os, pathlib, signal, subprocess, sys, threading, time, uuid

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "v3"))
import lease as v3      # noqa: E402  read-only use: identity, alive, write, now
import holders as h3    # noqa: E402  read-only use: load, matching, inspect, locked; restore only if the holder itself died

FACTORY = HERE.parents[1]
FAST = bool(os.environ.get("SELECTIVE_FAST"))
GRACE = float(os.environ.get("SELECTIVE_GRACE", 20))
HOLDER_MIB = (400, 800)


def T(live, fast):
    return fast if FAST else live


def proc_fields(pid):
    try:
        s = pathlib.Path(f"/proc/{pid}/stat").read_text(); return s[s.rfind(")") + 2:].split()
    except OSError:
        return None


def proc_state(pid):
    f = proc_fields(pid); return f[0] if f else None


def own_members(pgid, lease_dir):
    """PIDs in process group pgid that carry this lease's environment. Only these are ever signalled as 'our job'."""
    tag = ("GUI_GPU_LEASE=" + str(lease_dir)).encode(); out = []
    for p in pathlib.Path("/proc").glob("[0-9]*"):
        f = proc_fields(p.name)
        if not f or f[0] == "Z" or int(f[2]) != pgid:
            continue
        try:
            if tag in (p / "environ").read_bytes().split(b"\0"):
                out.append(int(p.name))
        except OSError:
            pass
    return out


def signal_members(pgid, lease_dir, sig):
    for pid in own_members(pgid, lease_dir):
        try:
            os.kill(pid, sig)
        except ProcessLookupError:
            pass


# ---------------------------------------------------------------- backends
class Live:
    name = "live"
    registry = HERE / "private/allocations.json"

    def snapshot(self):
        q = subprocess.check_output(["nvidia-smi", "--query-gpu=index,uuid,memory.used,utilization.gpu,utilization.memory", "--format=csv,noheader,nounits"], text=True, timeout=30)
        a = subprocess.check_output(["nvidia-smi", "--query-compute-apps=gpu_uuid,pid,used_gpu_memory", "--format=csv,noheader,nounits"], text=True, timeout=30)
        num = lambda x: int(x) if x.strip().lstrip("-").isdigit() else -1
        gpus = [dict(index=int(r[0]), uuid=r[1].strip(), memory_mib=num(r[2]), utilization=num(r[3]), memory_utilization=num(r[4])) for r in csv.reader(q.strip().splitlines()) if len(r) == 5]
        procs = [dict(gpu_uuid=r[0].strip(), pid=int(r[1]), memory_mib=num(r[2])) for r in csv.reader(a.strip().splitlines()) if len(r) == 3]
        return dict(at=v3.now(), gpus=gpus, gpu_processes=procs)

    def profile(self):
        return h3.load()  # verifies the holder source hash and the GPU index-to-UUID order

    def parent_env_ok(self, profile, ident):
        proc = pathlib.Path("/proc") / str(ident["pid"])
        env = dict(b.decode().split("=", 1) for b in (proc / "environ").read_bytes().split(b"\0") if b"=" in b)
        return str((proc / "cwd").resolve()) == profile["cwd"] and env == profile["env"] and proc.stat().st_uid == profile["uid"]

    @contextlib.contextmanager
    def exclusive(self):
        with (FACTORY / "queue/factory_gpu.lock").open("a") as f:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); yield

    def holder_lock(self):
        return h3.locked()

    def v3_inspect(self, profile, ident):
        return h3.inspect(profile, ident)

    def relaunch(self, profile, d):
        return h3.restore(profile, d)


class Fake:
    """CPU-only stand-in used by the synthetic tests: real processes, file-declared 'CUDA contexts'."""
    name = "fake"

    def __init__(self, d):
        self.d = pathlib.Path(d); self.registry = self.d / "allocations.json"

    def profile(self):
        return json.loads((self.d / "holder.json").read_text())

    def snapshot(self):
        gpus, procs = [], []
        for g in self.profile()["gpus"]:
            util = mem = 0
            for f in sorted((self.d / "cuda" / str(g["index"])).glob("*")):
                try:
                    rec = json.loads(f.read_text())
                except (OSError, ValueError):
                    continue
                if not v3.alive(rec["identity"]):
                    continue
                procs.append(dict(gpu_uuid=g["uuid"], pid=rec["identity"]["pid"], memory_mib=rec.get("memory_mib", 536)))
                mem += rec.get("memory_mib", 536) + 9
                if proc_state(rec["identity"]["pid"]) not in ("T", "t"):
                    util += rec.get("utilization", 88)
            gpus.append(dict(index=g["index"], uuid=g["uuid"], memory_mib=mem, utilization=min(util, 100), memory_utilization=min(util // 5, 100)))
        return dict(at=v3.now(), gpus=gpus, gpu_processes=procs)

    def parent_env_ok(self, profile, ident):
        return True

    @contextlib.contextmanager
    def exclusive(self):
        with (self.d / "factory.lock").open("a") as f:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); yield

    @contextlib.contextmanager
    def holder_lock(self):
        with (self.d / "holder.lock").open("a") as f:
            fcntl.flock(f, fcntl.LOCK_EX); yield

    def v3_inspect(self, profile, ident):
        return None

    def relaunch(self, profile, d):
        with (pathlib.Path(d) / "holder.log").open("ab") as log:
            p = subprocess.Popen(profile["argv"], cwd=profile["cwd"], stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        v3.write(pathlib.Path(d) / ("holder-launch-" + str(time.time_ns()) + ".json"), dict(at=v3.now(), identity=v3.identity(p.pid)), True)


def backend():
    return Fake(os.environ["SELECTIVE_FAKE_DIR"]) if os.environ.get("SELECTIVE_FAKE_DIR") else Live()


# ---------------------------------------------------------------- holder inspection (per GPU; mirrors v3 holders.inspect)
def heartbeat(profile):
    try:
        return json.loads(pathlib.Path(profile["status_path"]).read_text())
    except (OSError, ValueError):
        return None


def inspect(B, profile, parent, stopped_ok=(), holder_cuda=None, snap=None, tolerate_foreign=False):
    """Structured, non-raising check of the holder. stopped_ok: GPU indices whose worker is allowed to be stopped
    (reserved GPUs). holder_cuda: {uuid: CUDA pid recorded for the holder context at lease start}. tolerate_foreign: an
    extra CUDA context next to a computing holder worker is recorded (never signalled) instead of failing the check."""
    out = dict(at=v3.now(), parent=parent, workers=[], problems=[], foreign={})
    if not parent or not v3.alive(parent):
        out["problems"].append("holder parent absent or PID reused"); out["ok"] = False; return out
    try:
        if not B.parent_env_ok(profile, parent):
            out["problems"].append("holder cwd/environment/uid differs from the original")
    except OSError as e:
        out["problems"].append(f"holder parent unreadable: {e}")
    hb = heartbeat(profile)
    if not hb or hb.get("pid") != parent["pid"]:
        out["problems"].append("holder heartbeat missing or from another process"); out["ok"] = False; return out
    out["heartbeat_age_seconds"] = round(time.time() - hb["at"], 1)
    if out["heartbeat_age_seconds"] > 20:
        out["problems"].append("holder heartbeat stale")
    if len(hb["gpus"]) != len(profile["gpus"]):
        out["problems"].append("holder worker count differs")
    snap = snap or B.snapshot()
    for row in hb["gpus"]:
        g = next((x for x in snap["gpus"] if x["index"] == row["gpu"]), None); w = v3.identity(row["worker_pid"]); f = proc_fields(row["worker_pid"]) if w else None
        rec = dict(gpu=row["gpu"], gpu_uuid=g and g["uuid"], identity=w, proc_state=f and f[0], memory_mib=g and g["memory_mib"], utilization=g and g["utilization"],
                   cuda_pids=[p["pid"] for p in snap["gpu_processes"] if g and p["gpu_uuid"] == g["uuid"]], problems=[])
        if not w or not f:
            rec["problems"].append("worker missing")
        elif int(f[1]) != parent["pid"]:
            rec["problems"].append("worker not supervised by the holder parent")
        elif row["gpu"] in stopped_ok:
            pass  # reserved for research: the worker may be stopped and a job of ours may share the GPU
        else:
            if f[0] in ("T", "t"):
                rec["problems"].append("worker stopped on a GPU that is not reserved")
            known = (holder_cuda or {}).get(rec["gpu_uuid"]); extra = [p for p in rec["cuda_pids"] if p != known] if known else rec["cuda_pids"][1:]
            if tolerate_foreign and extra and (known is None or known in rec["cuda_pids"]):
                rec["foreign_cuda_pids"] = extra; out["foreign"][str(row["gpu"])] = extra
            else:
                if not g or not HOLDER_MIB[0] <= g["memory_mib"] <= HOLDER_MIB[1]:
                    rec["problems"].append("unexpected per-device memory")
                if len(rec["cuda_pids"]) != 1:
                    rec["problems"].append("unexpected CUDA context count")
                elif known not in (None, rec["cuda_pids"][0]):
                    rec["problems"].append("CUDA context is not the holder's recorded one")
            if not g or g["utilization"] < 1:
                rec["problems"].append("holder computation not observed")
        out["workers"].append(rec); out["problems"] += [f"GPU {row['gpu']}: {p}" for p in rec["problems"]]
    out["ok"] = not out["problems"]; return out


# ---------------------------------------------------------------- durable records
def manifest(d):
    d = pathlib.Path(d); b = (d / "lease.json").read_bytes()
    assert hashlib.sha256(b).hexdigest() == (d / "lease.sha256").read_text().strip(), "lease manifest mutated"
    return d, json.loads(b)


def outstanding(d):
    """Suspension intents that have no verified resume receipt."""
    done = set()
    for f in d.glob("gpu-*-resumed-*.json"):
        r = json.loads(f.read_text())
        if r.get("verified"):
            done.add(r["intent"])
    return [dict(json.loads(f.read_text()), file=f.name) for f in sorted(d.glob("gpu-*-intent-*.json")) if f.name not in done]


@contextlib.contextmanager
def registry(B):
    B.registry.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with open(str(B.registry) + ".lock", "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            reg = json.loads(B.registry.read_text())
        except (OSError, ValueError):
            reg = {}
        box = [reg]; yield box
        tmp = pathlib.Path(str(B.registry) + ".tmp"); tmp.write_text(json.dumps(box[0], indent=1)); tmp.replace(B.registry)


def log_event(d, **kw):
    with (d / "events.jsonl").open("a") as f:
        f.write(json.dumps(dict(at=v3.now(), **kw)) + "\n")


# ---------------------------------------------------------------- per-GPU suspend / resume
def gpu_row(snap, uuid_):
    return next(g for g in snap["gpus"] if g["uuid"] == uuid_)


def cuda_on(snap, uuid_):
    return [p["pid"] for p in snap["gpu_processes"] if p["gpu_uuid"] == uuid_]


def suspend_worker(d, B, m, g):
    """Stop the holder worker of ONE GPU. Returns (True, None) or (False, reason); on refusal the worker is left running."""
    profile = B.profile()
    with B.holder_lock():
        found = h3.matching(profile)
        if not found or found[0] != m["holder_parent"]:
            return False, "holder parent absent or changed"
        w = g["worker"]; f = proc_fields(w["pid"])
        if not v3.alive(w) or not f or int(f[1]) != m["holder_parent"]["pid"]:
            return False, "holder worker identity changed"
        if f[0] in ("T", "t"):
            return False, "holder worker already stopped by something else"
        snap = B.snapshot(); row = gpu_row(snap, g["uuid"])
        if cuda_on(snap, g["uuid"]) != [g["holder_cuda_pid"]] or not HOLDER_MIB[0] <= row["memory_mib"] <= HOLDER_MIB[1]:
            return False, "foreign_workload: CUDA contexts on the GPU are not exactly the holder's"
        name = f"gpu-{g['index']}-intent-{time.time_ns()}.json"
        v3.write(d / name, dict(at=v3.now(), lease_id=m["lease_id"], gpu_index=g["index"], gpu_uuid=g["uuid"], worker=w, holder_cuda_pid=g["holder_cuda_pid"], signal="SIGSTOP"), True)
        os.kill(w["pid"], signal.SIGSTOP)
        ok = False; quiet = 0; why = "worker did not stop"; end = time.time() + T(45, 4)
        while time.time() < end:
            time.sleep(T(1.0, 0.1)); snap = B.snapshot(); row = gpu_row(snap, g["uuid"])
            if proc_state(w["pid"]) not in ("T", "t"):
                quiet = 0; continue
            if cuda_on(snap, g["uuid"]) != [g["holder_cuda_pid"]]:
                why = "foreign_workload: another CUDA context appeared while suspending"; break
            quiet = quiet + 1 if row["utilization"] <= 5 else 0; why = "GPU did not become idle after the worker stopped"
            if quiet >= 2:
                ok = True; break
        if ok:
            log_event(d, event="worker_suspended", gpu=g["index"], intent=name, worker=w); return True, name
        os.kill(w["pid"], signal.SIGCONT)  # give the GPU straight back; nothing of ours was launched
        v3.write(d / f"gpu-{g['index']}-resumed-{time.time_ns()}.json", dict(at=v3.now(), intent=name, by="owner-abort", worker=w, verified=proc_state(w["pid"]) not in ("T", "t"), reason=why), True)
        log_event(d, event="suspension_aborted", gpu=g["index"], reason=why); return False, why


def resume_worker(d, B, intent, by):
    """SIGCONT the worker named in an intent record and verify it computes again. Idempotent."""
    w = intent["worker"]; u = intent["gpu_uuid"]; notes = []
    if not v3.alive(w):
        raise RuntimeError(f"GPU {intent['gpu_index']}: suspended holder worker no longer exists")
    end = time.time() + T(90, 3)  # our own job's CUDA context must be gone before the holder computes again
    while time.time() < end:
        extra = [p for p in cuda_on(B.snapshot(), u) if p != intent["holder_cuda_pid"]]
        if not extra:
            break
        time.sleep(T(2, 0.1))
    else:
        notes.append(f"CUDA context(s) {extra} not attributable to the holder were still present at resume; not signalled")
    os.kill(w["pid"], signal.SIGCONT)
    seen = []; good = 0; end = time.time() + T(90, 5)
    while time.time() < end:
        time.sleep(T(2, 0.1)); row = gpu_row(B.snapshot(), u); st = proc_state(w["pid"]); seen.append(row["utilization"])
        good = good + 1 if st not in ("T", "t", None) and row["utilization"] >= 50 else 0
        if good >= 2:
            break
    ok = good >= 2
    v3.write(d / f"gpu-{intent['gpu_index']}-resumed-{time.time_ns()}.json", dict(at=v3.now(), intent=intent["file"], by=by, worker=w, proc_state=proc_state(w["pid"]), utilization_samples=seen[-6:], verified=ok, notes=notes), True)
    log_event(d, event="worker_resumed" if ok else "resume_unverified", gpu=intent["gpu_index"], by=by, notes=notes)
    if not ok:
        raise RuntimeError(f"GPU {intent['gpu_index']}: holder worker resumed but computation not observed")


# ---------------------------------------------------------------- restoration (owner at exit, watchdog, or CLI)
def _restore(d, B, owner_releasing, by):
    d, m = manifest(d); rp = d / "restoration_report.json"
    if rp.exists() and json.loads(rp.read_text()).get("verified"):
        return json.loads(rp.read_text())
    if v3.alive(m["owner"]) and not owner_releasing:
        raise RuntimeError("lease owner still alive")
    anomalies = []
    for f in sorted((d / "jobs").glob("*.identity.json")):  # 1. nothing of ours may still run
        j = json.loads(f.read_text())
        if own_members(j["pgid"], d):
            signal_members(j["pgid"], d, signal.SIGTERM); end = time.time() + GRACE
            while own_members(j["pgid"], d) and time.time() < end:
                time.sleep(0.2)
            signal_members(j["pgid"], d, signal.SIGKILL); end = time.time() + 10
            while own_members(j["pgid"], d) and time.time() < end:
                time.sleep(0.2)
            if own_members(j["pgid"], d):
                raise RuntimeError(f"own job {j['name']} still alive; nothing else signalled")
            anomalies.append(f"job {j['name']} was still running at restoration and was terminated")
    profile = B.profile(); relaunched = False
    with B.holder_lock():
        found = h3.matching(profile)  # raises on duplicate parents: fail closed
        if not found:  # 2a. the holder itself died during the lease: exact relaunch through the validated v3 path
            anomalies.append("holder parent was absent at restoration; relaunched from the registered profile")
            B.relaunch(profile, d); relaunched = True
            for _ in range(int(T(60, 100))):
                found = h3.matching(profile)
                if found and heartbeat(profile) and heartbeat(profile).get("pid") == found[0]["pid"]:
                    break
                time.sleep(T(2, 0.1))
            for it in outstanding(d):
                v3.write(d / f"gpu-{it['gpu_index']}-resumed-{time.time_ns()}.json", dict(at=v3.now(), intent=it["file"], by=by, verified=True, superseded_by_holder_relaunch=True), True)
        parent = found[0]
        if parent != m["holder_parent"] and not relaunched:
            anomalies.append("holder parent identity differs from the one recorded at lease start")
        for it in outstanding(d):  # 2b. resume exactly the workers this lease stopped
            resume_worker(d, B, it, by)
        err = None; checks = None; hc = None if relaunched else {g["uuid"]: g["holder_cuda_pid"] for g in m["gpus"]}
        for _ in range(int(T(30, 30))):  # 3. all GPUs, twice, a few seconds apart
            a = inspect(B, profile, parent, holder_cuda=hc, tolerate_foreign=True)
            if a["ok"]:
                time.sleep(T(6, 0.3)); b = inspect(B, profile, parent, holder_cuda=hc, tolerate_foreign=True)
                if b["ok"] and b["parent"] == a["parent"]:
                    checks = [a, b]; break
                err = b["problems"]
            else:
                err = a["problems"]
            time.sleep(T(2, 0.1))
        if not checks:
            raise RuntimeError("holder not verified on all GPUs: " + "; ".join(err or []))
        if checks[1]["foreign"]:
            anomalies.append(f"unattributed CUDA contexts present at restoration (GPU: pids) {checks[1]['foreign']}; not signalled")
        try:
            B.v3_inspect(profile, parent); v3ok = True  # the unmodified v3 check as an independent confirmation (live only)
        except Exception as e:  # noqa: BLE001
            if not checks[1]["foreign"]:
                raise
            v3ok = False; anomalies.append(f"strict v3 check not passed because of the unattributed contexts: {e!r}")
    intents = sorted(f.name for f in d.glob("gpu-*-intent-*.json"))
    touched = sorted({json.loads((d / f).read_text())["gpu_index"] for f in intents})
    report = dict(at=v3.now(), verified=True, by=by, lease_id=m["lease_id"], holder_parent=parent, holder_parent_unchanged=parent == m["holder_parent"], holder_relaunched=relaunched,
                  duplicate_holder_parents=False, gpus_ever_reserved=touched, gpus_never_reserved=[g["index"] for g in m["gpus"] if g["index"] not in touched],
                  suspension_intents=len(intents), verified_resume_receipts=len(intents) - len(outstanding(d)), outstanding_suspensions=len(outstanding(d)),
                  final_checks=checks, v3_inspect_passed=v3ok if B.name == "live" else "not_applicable_fake_backend", anomalies=anomalies)
    v3.write(rp, report, True)
    with registry(B) as box:
        box[0] = {k: v for k, v in box[0].items() if v["lease_id"] != m["lease_id"]}
    log_event(d, event="restoration_complete", by=by, anomalies=anomalies)
    return report


def restore(d, B=None, owner_releasing=False, by="cli"):
    d = pathlib.Path(d); B = B or backend()
    with (d / "restoration.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _restore(d, B, owner_releasing, by)


def verify(d, B=None):
    d, m = manifest(d); B = B or backend(); rp = d / "restoration_report.json"
    if not rp.exists():
        raise RuntimeError("restoration incomplete")
    r = json.loads(rp.read_text()); profile = B.profile(); found = h3.matching(profile)
    if not found:
        raise RuntimeError("holder no longer running")
    a = inspect(B, profile, found[0], tolerate_foreign=True)
    if not a["ok"] or outstanding(d):
        raise RuntimeError("holder check failed: " + "; ".join(a["problems"] + [f"outstanding suspension {x['file']}" for x in outstanding(d)]))
    if not a["foreign"]:
        B.v3_inspect(profile, found[0])
    v3.write(d / ("verification-" + uuid.uuid4().hex + ".json"), dict(at=v3.now(), verified=True, check=a, strict_v3_check=not a["foreign"], report_at=r["at"]), True)
    return r


def watchdog(d):
    d, m = manifest(d); B = backend()
    while v3.alive(m["owner"]):
        time.sleep(T(5, 0.2))
    while True:
        try:
            with B.exclusive():
                restore(d, B, by="watchdog")
            print(v3.now(), "restoration complete", flush=True); return
        except Exception as e:  # noqa: BLE001  keep trying; every failure is recorded
            v3.write(d / ("recovery-failure-" + uuid.uuid4().hex + ".json"), dict(at=v3.now(), error=repr(e)), True)
            print(v3.now(), "restoration pending:", repr(e), flush=True); time.sleep(T(30, 0.5))


# ---------------------------------------------------------------- the lease owner: scheduler + monitor
class Job:
    def __init__(self, spec):
        self.spec = spec; self.name = spec["name"]; self.state = "pending"; self.proc = None; self.pgid = None; self.ident = None
        self.gpu = None; self.exit_code = None; self.timed_out = False; self.violation = None; self.started = self.ended = self.term_at = None; self.peak_mib = 0; self.util = []

    def record(self):
        return dict(name=self.name, state=self.state, exit_code=self.exit_code, timed_out=self.timed_out, violation=self.violation, gpu_index=self.gpu and self.gpu["index"], gpu_uuid=self.gpu and self.gpu["uuid"],
                    identity=self.ident, pgid=self.pgid, started=self.started, ended=self.ended, runtime_seconds=None if not self.started else round((self.ended or time.time()) - self.started, 1),
                    peak_gpu_memory_mib=self.peak_mib, mean_gpu_utilization=round(sum(self.util) / len(self.util), 1) if self.util else None)


class Owner:
    def __init__(self, d, spec, B):
        self.d, self.spec, self.B = d, spec, B; self.jobs = [Job(j) for j in spec["jobs"]]; self.stopping = threading.Event(); self.done = threading.Event()
        names = [j.name for j in self.jobs]; assert len(set(names)) == len(names), "duplicate job names"
        for j in self.jobs:
            assert all(a in names for a in j.spec.get("after", [])), f"{j.name}: unknown dependency"

    def status(self):
        v3.write(self.d / "status.json", dict(at=v3.now(), lease_id=self.m["lease_id"], gpus=[{k: v for k, v in g.items() if k != "job_obj"} for g in self.gpus], jobs=[j.record() for j in self.jobs]))

    def set_state(self, g, state, **kw):
        g.update(state=state, since=v3.now(), **kw); log_event(self.d, event="gpu_state", gpu=g["index"], uuid=g["uuid"], state=state, **{k: v for k, v in kw.items() if k != "worker"})

    def sample(self):
        snap = self.B.snapshot(); hb = heartbeat(self.profile) or {}; rows = []
        for g in self.gpus:
            r = gpu_row(snap, g["uuid"]); cur = g.get("job_obj"); cuda = []; extra = 0
            for p in snap["gpu_processes"]:
                if p["gpu_uuid"] != g["uuid"]:
                    continue
                if p["pid"] == g["holder_cuda_pid"]:
                    who = "echo_holder_worker"
                elif g["state"] == "reserved_for_research" and (cur or time.time() - g.get("last_job_end", 0) < 90) and extra < 1 + int(cur.spec.get("extra_gpu_processes", 0) if cur else 0):
                    who = "research:" + (cur.name if cur else g.get("last_job", "?")); extra += 1
                else:
                    who = "unattributed"
                cuda.append(dict(pid=p["pid"], memory_mib=p["memory_mib"], attributed_to=who))
            owner = {"holder_running": "echo_holder", "restored": "echo_holder", "foreign_workload": "echo_holder+unattributed"}.get(g["state"], "research:" + (cur.name if cur else "(allocating or releasing)"))
            rows.append(dict(index=g["index"], uuid=g["uuid"], utilization=r["utilization"], memory_mib=r["memory_mib"], memory_utilization=r["memory_utilization"], lease_state=g["state"], owner=owner,
                             holder_worker=dict(g["worker"], proc_state=proc_state(g["worker"]["pid"]), alive=v3.alive(g["worker"])), cuda_processes=cuda))
        return dict(at=v3.now(), lease_id=self.m["lease_id"], holder_parent_alive=v3.alive(self.m["holder_parent"]), heartbeat_age_seconds=round(time.time() - hb.get("at", 0), 1), gpus=rows), snap

    def monitor(self):
        period = float(self.spec.get("sample_seconds", 5))
        with (self.d / "monitor.jsonl").open("a") as f:
            while not self.done.is_set():
                try:
                    rec, _ = self.sample(); f.write(json.dumps(rec) + "\n"); f.flush()
                except Exception as e:  # noqa: BLE001  a failed nvidia-smi call must not stop the lease
                    f.write(json.dumps(dict(at=v3.now(), error=repr(e))) + "\n"); f.flush()
                self.done.wait(period)

    def start_job(self, j, g):
        env = os.environ.copy(); env.update(j.spec.get("env", {})); env.update(CUDA_VISIBLE_DEVICES=g["uuid"], GUI_GPU_LEASE=str(self.d), GUI_GPU_LEASE_JOB=j.name)
        j.log = open(self.d / "jobs" / f"{j.name}.log", "ab"); j.gpu = g
        # job_exec.py sets PR_SET_PDEATHSIG and then execs the job: the job dies with this owner. No preexec_fn (a monitor thread is running).
        j.proc = subprocess.Popen([sys.executable, str(HERE / "job_exec.py"), str(os.getpid()), *j.spec["argv"]], cwd=j.spec.get("cwd"), env=env, stdout=j.log, stderr=subprocess.STDOUT, start_new_session=True)
        j.pgid = j.proc.pid; j.ident = v3.identity(j.proc.pid); j.started = time.time(); j.state = "running"; g["job_obj"] = j; g["job"] = j.name
        v3.write(self.d / "jobs" / f"{j.name}.identity.json", dict(at=v3.now(), name=j.name, identity=j.ident, pgid=j.pgid, gpu_uuid=g["uuid"], gpu_index=g["index"], argv=j.spec["argv"]), True)
        log_event(self.d, event="job_started", job=j.name, gpu=g["index"], identity=j.ident)

    def stop_job(self, j, why):
        if j.state == "running":
            j.violation = j.violation or why; j.term_at = j.term_at or time.time(); signal_members(j.pgid, self.d, signal.SIGTERM)

    def reap(self, j):
        if j.proc.poll() is None:
            if j.term_at and time.time() - j.term_at > GRACE:
                signal_members(j.pgid, self.d, signal.SIGKILL)
            return False
        if own_members(j.pgid, self.d):  # leader gone, stragglers of ours remain
            j.ended = j.ended or time.time(); signal_members(j.pgid, self.d, signal.SIGKILL if time.time() - j.ended > GRACE else signal.SIGTERM); return False
        j.exit_code = j.proc.returncode; j.ended = j.ended or time.time(); j.state = "exited"; j.log.close()
        log_event(self.d, event="job_exited", job=j.name, exit_code=j.exit_code, timed_out=j.timed_out, violation=j.violation); return True

    def ready(self, j):
        deps = [x for x in self.jobs if x.name in j.spec.get("after", [])]
        if any(x.state in ("exited", "cancelled", "refused") and not (x.state == "exited" and x.exit_code == 0 and not x.violation) for x in deps):
            j.state = "cancelled"; j.violation = "a dependency did not succeed"; return False
        return all(x.state == "exited" for x in deps)

    def next_job(self, g):
        for j in self.jobs:
            if j.state == "pending" and j.spec.get("gpu_index", g["index"]) == g["index"] and self.ready(j):
                return j
        return None

    def release(self, g, by="owner"):
        for it in [x for x in outstanding(self.d) if x["gpu_uuid"] == g["uuid"]]:
            with self.B.holder_lock():
                resume_worker(self.d, self.B, it, by)
        with registry(self.B) as box:
            box[0].pop(g["uuid"], None)
        g.pop("job_obj", None); g.pop("job", None); self.set_state(g, "restored")

    def run(self):
        d, B, spec = self.d, self.B, self.spec
        self.profile = B.profile(); found = h3.matching(self.profile)
        if not found:
            raise RuntimeError("the ECHO holder is not running; v5 only lends GPUs from a healthy holder")
        first = inspect(B, self.profile, found[0], tolerate_foreign=True)
        if not first["ok"]:
            raise RuntimeError("holder not healthy on all GPUs before the lease: " + "; ".join(first["problems"]))
        with registry(B) as box:
            if box[0]:
                raise RuntimeError("another selective lease still has GPUs allocated: " + json.dumps(box[0]))
        allowed = spec.get("allowed_gpu_indices", [w["gpu"] for w in first["workers"]])
        assert all(j.spec.get("gpu_index", allowed[0]) in allowed for j in self.jobs), "a job is pinned to a GPU outside allowed_gpu_indices"
        self.gpus = [dict(index=w["gpu"], uuid=w["gpu_uuid"], worker=w["identity"], holder_cuda_pid=None if w.get("foreign_cuda_pids") else w["cuda_pids"][0], allowed=w["gpu"] in allowed and not w.get("foreign_cuda_pids"),
                          state="foreign_workload" if w.get("foreign_cuda_pids") else "holder_running", since=v3.now()) for w in first["workers"]]
        self.m = dict(version=5, at=v3.now(), lease_id=uuid.uuid4().hex, owner=v3.identity(os.getpid()), controller_sha256=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(), backend=B.name,
                      holder_parent=found[0], holder_script_sha256=self.profile.get("script_sha256"), gpus=[{k: g[k] for k in ("index", "uuid", "worker", "holder_cuda_pid", "allowed")} for g in self.gpus],
                      allowed_gpu_indices=allowed, max_parallel=int(spec.get("max_parallel", len(allowed))), spec_sha256=hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest(),
                      mode="selective per-GPU SIGSTOP/SIGCONT of the original holder workers; unallocated GPUs are never signalled", initial_check=first)
        v3.write(d / "lease.json", self.m, True); (d / "lease.sha256").write_text(hashlib.sha256((d / "lease.json").read_bytes()).hexdigest() + "\n"); (d / "lease.sha256").chmod(0o400)
        v3.write(d / "spec.json", spec, True); (d / "jobs").mkdir(mode=0o700)
        with (d / "watchdog.log").open("a") as log:
            w = subprocess.Popen([sys.executable, str(pathlib.Path(__file__).resolve()), "watchdog", str(d)], start_new_session=True, stdout=log, stderr=subprocess.STDOUT)
        v3.write(d / "watchdog.json", v3.identity(w.pid), True)
        for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(s, lambda *_: self.stopping.set())
        mon = threading.Thread(target=self.monitor, daemon=True); mon.start(); ok = False
        try:
            self.loop()
        finally:
            for j in self.jobs:
                self.stop_job(j, "lease ending")
            end = time.time() + GRACE + 15
            while any(j.state == "running" and not self.reap(j) for j in self.jobs) and time.time() < end:
                time.sleep(0.2)
            try:
                report = restore(d, B, owner_releasing=True, by="owner"); ok = True
                for g in self.gpus:
                    if g["state"] == "reserved_for_research":
                        g.pop("job_obj", None); self.set_state(g, "restored")
            finally:
                self.done.set(); mon.join(timeout=15)
                try:
                    rec, _ = self.sample()
                    with (d / "monitor.jsonl").open("a") as f:
                        f.write(json.dumps(dict(rec, final=True)) + "\n")
                except Exception:  # noqa: BLE001
                    pass
                self.status()
        good = all(j.state == "exited" and j.exit_code == 0 and not j.violation for j in self.jobs)
        v3.write(d / "result.json", dict(at=v3.now(), all_jobs_succeeded=good, jobs=[j.record() for j in self.jobs], restoration_verified=ok, anomalies=report["anomalies"]), True)
        v3.write(d / "released.json", dict(at=v3.now(), all_jobs_succeeded=good, original_holder_workers_restored=True, holder_parent_unchanged=report["holder_parent_unchanged"]), True)
        return 0 if good else 1

    def loop(self):
        B = self.B; tick = T(1.0, 0.1); self.t0 = time.time()
        while True:
            # 1. finished jobs: hand the GPU to the next ready job, or give it back to the holder at once
            for g in self.gpus:
                j = g.get("job_obj")
                if g["state"] != "reserved_for_research" or j is None or not self.reap(j):
                    continue
                g["last_job_end"] = time.time(); g["last_job"] = j.name; g["job_obj"] = None; nxt = None if self.stopping.is_set() else self.next_job(g)
                if nxt is not None:
                    end = time.time() + T(60, 3); clean = False
                    while time.time() < end and not clean:  # our previous CUDA context must be gone; the stopped holder context stays
                        s = B.snapshot(); clean = cuda_on(s, g["uuid"]) == [g["holder_cuda_pid"]] and proc_state(g["worker"]["pid"]) in ("T", "t")
                        if not clean:
                            time.sleep(T(2, 0.1))
                    if clean:
                        log_event(self.d, event="gpu_handover", gpu=g["index"], previous=j.name, next=nxt.name); self.start_job(nxt, g); continue
                self.release(g)
            # 2. start pending jobs on GPUs that still run their holder
            if not self.stopping.is_set():
                for g in self.gpus:
                    busy = sum(1 for x in self.gpus if x["state"] == "reserved_for_research")
                    if busy >= self.m["max_parallel"]:
                        break
                    if not g["allowed"] or g["state"] not in ("holder_running", "restored") or time.time() < g.get("refused_until", 0):
                        continue
                    j = self.next_job(g)
                    if j is None:
                        continue
                    with registry(B) as box:
                        box[0][g["uuid"]] = dict(lease_id=self.m["lease_id"], directory=str(self.d), owner=self.m["owner"], gpu_index=g["index"], since=v3.now(), job=j.name)
                    self.set_state(g, "reserved_for_research", job=j.name)
                    ok, why = suspend_worker(self.d, B, self.m, g)
                    if not ok:
                        with registry(B) as box:
                            box[0].pop(g["uuid"], None)
                        g.pop("job", None); self.set_state(g, "foreign_workload" if "foreign" in why else "holder_running", refusal=why); g["refused_until"] = time.time() + T(120, 1.5)
                        continue
                    try:
                        self.start_job(j, g)
                    except Exception as e:  # noqa: BLE001  a job that cannot start must not keep the GPU
                        j.state = "refused"; j.violation = f"could not start: {e!r}"; self.release(g)
            # 3. GPUs marked foreign become allocatable again once only the holder context remains
            snap = B.snapshot()
            for g in self.gpus:
                if g["state"] == "foreign_workload" and time.time() > g.get("refused_until", 0) and cuda_on(snap, g["uuid"]) == [g["holder_cuda_pid"]]:
                    self.set_state(g, "holder_running")
                if g["state"] in ("holder_running", "restored") and cuda_on(snap, g["uuid"]) != [g["holder_cuda_pid"]]:
                    self.set_state(g, "foreign_workload", refusal="unattributed CUDA context on an unallocated GPU; nothing signalled"); g["refused_until"] = time.time() + T(120, 1.5)
            # 4. limits and violations: only our own job is ever stopped
            for g in self.gpus:
                j = g.get("job_obj")
                if g["state"] != "reserved_for_research" or j is None or j.state != "running":
                    continue
                r = gpu_row(snap, g["uuid"]); j.peak_mib = max(j.peak_mib, r["memory_mib"]); j.util.append(r["utilization"])
                others = [p for p in cuda_on(snap, g["uuid"]) if p != g["holder_cuda_pid"]]
                if len(others) > 1 + int(j.spec.get("extra_gpu_processes", 0)):
                    self.stop_job(j, "more CUDA contexts on the reserved GPU than this job declared; our job stopped, nothing else signalled")
                if r["memory_mib"] - 545 > j.spec.get("memory_gib", 80) * 1024:
                    self.stop_job(j, f"memory budget exceeded: {r['memory_mib']} MiB")
                if j.spec.get("timeout_seconds") and time.time() - j.started > j.spec["timeout_seconds"] and not j.timed_out:
                    j.timed_out = True; self.stop_job(j, "job timeout")
                if self.stopping.is_set():
                    self.stop_job(j, "lease owner received a termination signal")
            if not v3.alive(self.m["holder_parent"]) and not self.stopping.is_set():
                log_event(self.d, event="holder_parent_died_during_lease"); self.stopping.set()
            if self.stopping.is_set():
                for j in self.jobs:
                    if j.state == "pending":
                        j.state = "cancelled"
            for j in self.jobs:
                if j.state == "pending":
                    self.ready(j)  # cancels jobs whose dependency failed
            self.status()
            if all(j.state in ("exited", "cancelled", "refused") for j in self.jobs) and not any(g["state"] == "reserved_for_research" for g in self.gpus):
                return
            if self.spec.get("lease_timeout_seconds") and time.time() - self.t0 > self.spec["lease_timeout_seconds"] and not self.stopping.is_set():
                log_event(self.d, event="lease_timeout"); self.stopping.set()
            time.sleep(tick)


def run(directory, spec_path):
    B = backend(); d = pathlib.Path(directory).resolve(); spec = json.loads(pathlib.Path(spec_path).read_text())
    d.mkdir(parents=True, exist_ok=False, mode=0o700)
    with B.exclusive():
        return Owner(d, spec, B).run()


def main():
    p = argparse.ArgumentParser(); s = p.add_subparsers(dest="mode", required=True)
    z = s.add_parser("run"); z.add_argument("--directory", required=True); z.add_argument("spec")
    for mode in ("restore", "verify", "watchdog"):
        s.add_parser(mode).add_argument("directory")
    a = p.parse_args()
    if a.mode == "run":
        sys.exit(run(a.directory, a.spec))
    r = {"restore": restore, "verify": verify, "watchdog": watchdog}[a.mode](a.directory)
    if a.mode != "watchdog":
        print(json.dumps({k: r[k] for k in ("verified", "by", "gpus_ever_reserved", "gpus_never_reserved", "outstanding_suspensions", "anomalies")}, indent=1))


if __name__ == "__main__":
    main()
