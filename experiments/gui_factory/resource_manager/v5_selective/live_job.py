"""Short real CUDA job for the live validation of the selective lease. usage: live_job.py SECONDS [EXIT_CODE]"""
import json, os, pathlib, sys, time
import torch
assert os.environ.get("GUI_GPU_LEASE") and torch.cuda.device_count() == 1
a = torch.randn(8192, 8192, device="cuda", dtype=torch.float16); t = time.time(); n = 0
pathlib.Path(os.environ["GUI_GPU_LEASE"], "jobs", os.environ["GUI_GPU_LEASE_JOB"] + ".started.json").write_text(json.dumps({"pid": os.getpid(), "visible": os.environ["CUDA_VISIBLE_DEVICES"], "device": torch.cuda.get_device_name(0), "at": t}))
while time.time() - t < float(sys.argv[1]):
    torch.mm(a, a); torch.cuda.synchronize(); n += 1; time.sleep(0.01)
print("iterations", n, flush=True); sys.exit(int(sys.argv[2]) if len(sys.argv) > 2 else 0)
