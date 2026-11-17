# Persistent execution and recovery

Run from:
```bash
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
```

Attach/status:
```bash
tmux attach -t gui_training
tmux attach -t gui_factory
cat experiments/gui_factory/job_status.json
tail -f experiments/gui_factory/logs/08_b1_after_verified_smoke_v2.attempt1.log
tail -f experiments/gui_factory/learning-20261117-v2/logs/eligibility.log
tail -f experiments/gui_factory/learning-20261117-v2/leases/b1-v1/job.log
nvidia-smi
```
All six existing tmux queues remain available: gui_factory, gui_embeddings, gui_teacher, gui_relations, gui_training, gui_evaluation. The learning queue task is CPU-orchestrated and obtains its own nested GPU lease; do not mark it gpu=true or it would wait on its own factory lock. Mac/SSH disconnection does not stop these remote processes.

Refresh reports (CPU only):
```bash
python experiments/gui_factory/learning-20261117-v2/scripts/write_reports.py
```

Recover a crashed lease, after inspecting its private snapshot and logs:
```bash
python experiments/gui_factory/resource_manager/v2/restore_original_tasks.py experiments/gui_factory/learning-20261117-v2/leases/b1-v1
python experiments/gui_factory/resource_manager/v2/verify_restoration.py experiments/gui_factory/learning-20261117-v2/leases/b1-v1
```
The recovery command refuses to run while the lease owner is alive. Do not kill or restart original workloads manually. No busy-workload adapter has been validated.

Resume B1 from an existing complete checkpoint in a new lease (choose the actual checkpoint and a unique lease directory; preserve all failed logs):
```bash
export PYTHONPATH=experiments/gui_factory/learning-20261117-v2/deps
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python experiments/gui_factory/resource_manager/v2/acquire_gpu_lease.py \
  --directory experiments/gui_factory/learning-20261117-v2/leases/b1-resume-001 \
  --memory-gib 24 --timeout 3600 -- \
  experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python -u \
  experiments/gui_factory/learning-20261117-v2/scripts/train_bc.py --mode b1 \
  --resume experiments/gui_factory/learning-20261117-v2/runs/b1/checkpoint-0016
```
Run that command inside gui_training tmux. Resume verifies the frozen configuration and restores optimizer/scheduler/RNG state. Do not overwrite a completed run. If no complete checkpoint exists, retain the failure directory and create a versioned new run rather than pretending it resumed.

Source acquisition can be resumed with scripts/acquire.sh only before freezing a canonical pool; full shards are checksum-verified and reused. Revalidating/changing an already frozen pool requires a new version, not overwriting eligible manifests. CPU/GPU worker logs are under experiments/gui_factory/logs; new acquisition/audit logs are under learning-20261117-v2/logs; each lease has job.log, watchdog.log, private original_state.json, immutable lease.json and restoration_report.json. Model adapter/checkpoint hashes are under runs/*/checkpoint-*/manifest.json. The previous GPU monitor remains active in gui_factory.
