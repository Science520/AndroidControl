# Full B1 execution, status and recovery

Run on the server:
```bash
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
tmux attach -t gui_training
```

Status/logs:
```bash
cat experiments/gui_factory/job_status.json
tail -f experiments/gui_factory/learning-20261117-b1-full/leases/b1-full-v3/job.log
tail -f experiments/gui_factory/logs/12_three_pass_b1_release_v3.attempt1.log
nvidia-smi
```
Job11 trains359 updates and releases its GPU lease; job12 depends on successful completion, verifies checkpoint states, computes validation statistics/feasibility and seals reports. Both use persistent existing tmux workers and survive Mac/SSH disconnection. No model/test/selection job is scheduled afterward without a new gate.

Recovery after a crash (refuses a live owner or mismatched PID/start time):
```bash
python experiments/gui_factory/resource_manager/v2/restore_original_tasks.py experiments/gui_factory/learning-20261117-b1-full/leases/b1-full-v3
python experiments/gui_factory/resource_manager/v2/verify_restoration.py experiments/gui_factory/learning-20261117-b1-full/leases/b1-full-v3
```

An unfinished run can resume from its latest complete, hash-verified checkpoint under a NEW lease, inside gui_training:
```bash
export PYTHONPATH=experiments/gui_factory/learning-20261117-v2/deps
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python experiments/gui_factory/resource_manager/v2/acquire_gpu_lease.py \
  --directory experiments/gui_factory/learning-20261117-b1-full/leases/resume-001 \
  --memory-gib 24 --timeout 3600 -- \
  experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python -u \
  experiments/gui_factory/learning-20261117-b1-full/scripts/train_bc.py \
  --mode b1 --resume experiments/gui_factory/learning-20261117-b1-full/runs/b1/checkpoint-0120
```
Use the actual latest complete checkpoint, not necessarily0120. Do not resume or overwrite a completed/sealed run. Failed attempts and replayed exposures must remain logged; replay can exceed the original actual compute/exposure budget, and the release guard deliberately rejects an exact-three-exposure claim if records were replayed. A resumed research comparison therefore needs a new documented budget audit, not deletion of earlier logs.

Saved adapters, optimizer/scheduler/RNG states and SHA manifests are under runs/b1/checkpoint-*. Raw generated outputs and exact exposure/token/processor-grid records are under runs/b1/. Each lease contains private original-state information, immutable controller/child identities, per-attempt GPU samples and restoration proof. Do not publish private snapshots.

The existing annotation service remains in ac_prepare:review_service on remote127.0.0.1:8080. With the existing local8081→remote8080 forwarding, review at http://127.0.0.1:8081/projects/9/data/. Existing Projects1–8 remain unchanged. Review is visual-only; no action regions or automatic training approvals are inferred.
