"""Test job: declares a fake CUDA context on the GPU it was given, sleeps, exits. usage: fake_job.py DIR SECONDS [EXIT_CODE]"""
import json, os, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "v3"))
import lease as v3
d = pathlib.Path(sys.argv[1]); idx = os.environ["CUDA_VISIBLE_DEVICES"].rsplit("-", 1)[1]
(d / "cuda" / idx / f"job-{os.getpid()}").write_text(json.dumps({"identity": v3.identity(os.getpid()), "utilization": 25, "memory_mib": 8000}))
(d / f"ran-{os.environ['GUI_GPU_LEASE_JOB']}").write_text(os.environ["CUDA_VISIBLE_DEVICES"] + "|" + os.environ["GUI_GPU_LEASE"])
time.sleep(float(sys.argv[2])); sys.exit(int(sys.argv[3]) if len(sys.argv) > 3 else 0)
