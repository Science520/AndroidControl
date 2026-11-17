# GUI data factory — bounded pilot release

This is a working research prototype with persistent workers and a completed bounded pilot, not a finished large-scale training platform. Observed:41 steps/five episodes,41 screenshot and instruction embeddings,92 region embeddings,35 temporal differences,8 machine teacher candidates,406 evidence-bearing relations and10 human-review tasks. No semantic grounding accuracy or learning-efficiency improvement is claimed.

Read environment_report.md, dataset_inventory.md, resource_allocation.md, data_pipeline_report.md, representation_report.md, relational_mining_report.md, annotation_queue_report.md and training_baseline_report.md. Per-stage immutable manifests are inside datasets/ and runs/; artifact_manifest.json covers this release's static files. job_status.json and queue/jobs.sqlite3 are live mutable operational state and are excluded from that static manifest. release/ contains a frozen status/log snapshot.

## Attach to persistent workers

```bash
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
tmux attach -t gui_factory
tmux attach -t gui_embeddings
tmux attach -t gui_teacher
tmux attach -t gui_relations
tmux attach -t gui_training
tmux attach -t gui_evaluation
```

Each session has a queue window. gui_factory also has a monitor window; its pre-existing user window is preserved. Jobs survive SSH/laptop disconnection while the server/tmux process stays alive. Server reboot requires restarting workers; no service-manager boot integration is claimed. Idle workers wait and do not consume GPU compute.

## Status, logs and restart

```bash
cat experiments/gui_factory/job_status.json
tail -f experiments/gui_factory/logs/gpu_utilization.jsonl
tail -f experiments/gui_factory/logs/worker_embeddings.log
ls experiments/gui_factory/logs/*.attempt*.log
# Restart missing worker sessions/windows after reconnect/reboot:
experiments/remote_a100/runtime/review-env/bin/python experiments/gui_factory/scripts/start_workers.py
# Mark orphaned running jobs failed only if neither recorded process is alive:
experiments/remote_a100/runtime/review-env/bin/python experiments/gui_factory/scripts/jobs.py recover
# Retry a FAILED job only (example; already-successful jobs are rejected):
experiments/remote_a100/runtime/review-env/bin/python experiments/gui_factory/scripts/jobs.py retry 02_teacher_v1
# Submit a new versioned job spec:
experiments/remote_a100/runtime/review-env/bin/python experiments/gui_factory/scripts/jobs.py submit experiments/gui_factory/queue/NEW_JOB.json
```

Queue specs require id,class,argv,gpu,artifact,dependencies,timeout_seconds. Allowed classes:factory,embeddings,teacher,relations,training,evaluation. Use new IDs/output directories for changed datasets, code or protocols. Completion requires exit0 plus output-manifest checksum validation. Failed jobs retain logs and wait for an explicit retry; automatic unlimited retries are intentionally absent. Own job timeout can terminate only its child, never other research workloads. Source acquisition scripts resume verified files; image extraction resumes checksum-verified image shards; teacher resumes completed batches. Text/region stage retry recomputes its outputs from fixed inputs.

## Reproduce / extend

Pinned model revision and hashes: registry/encoders.json. Package versions: registry/*_requirements.freeze.txt. Acquisition plans and upstream Git/LFS checksums: datasets/*_sample/<revision>/{download_plan.json,plan.json,downloads.json,manifest.json}. Unified inputs and exclusions: datasets/unified_v2/. Frozen output configs: runs/representations_v1/config.json and runs/teacher_v1/config.json. Original source artifacts and old reports must not be edited.

Use scripts/embeddings.py --data <relative manifest JSONL> --run runs/NEW_VERSION for a new, validated train/unassigned pool. The current scripts are bounded-pilot implementations; acquisition adapters are only implemented for AndroidControl, AMEX and Uni-GUI-OpenMobile. AITW/CMGUI/MobileViews/MemGUI are researched, not claimed as imported. Exact cosine search and in-memory pilot assembly need sharded/ANN scaling work before million-example use. Additional-model disagreement, entity extraction, learned temporal encoders, unattended annotation-triggered scheduling, trained baseline and relational-utility experiments remain explicit future work.

No training job launched: insufficient valid training/validation data. No sealed pilot evaluation. No human annotation auto-approval. All87 existing tasks,77 submissions,1 draft and25 predictions match the prior backup. Four GPUs visible; personal quota and fifth-device access remain unresolved. The only stopped workload was verified artificial GPU load; it is not restarted.

