# GPU lease manager v3 — exact holder restoration

Policy amendment, 2026-11-17: the user explicitly authorizes restoration of the original ECHO GPU-utilization supplement stopped during factory preparation. This supersedes the earlier no-holder-restoration policy for that identified service. It does not authorize substitute CUDA loads or restarting completed Pancancer jobs.

The five default CLI wrappers in the parent directory now use v3. Historical v1/v2 controllers and B1 artifacts remain versioned; archived v1 wrapper bytes are in `../v1_cli_snapshot/`. Do not use historical controllers for new experiments. The six idle factory queue workers were migrated to versioned `scripts/jobs_v3.py`. Declared GPU jobs now require a positive `memory_gib` estimate and are automatically wrapped in the current lease manager; success waits for restoration. CPU orchestration jobs (`gpu: false`) may invoke the current lease wrapper themselves. Historical `scripts/jobs.py` is preserved and must not be used for new work. Local cooperative locks are not a cluster reservation.

## Run and recover

From repository root:

```bash
python experiments/gui_factory/resource_manager/acquire_gpu_lease.py --directory experiments/gui_factory/leases/UNIQUE_RUN --memory-gib 16 --timeout 3600 -- YOUR_COMMAND
python experiments/gui_factory/resource_manager/release_gpu_lease.py experiments/gui_factory/leases/UNIQUE_RUN
python experiments/gui_factory/resource_manager/verify_restoration.py experiments/gui_factory/leases/UNIQUE_RUN
```

Run long jobs within `tmux` (for example `tmux attach -t gui_training`). Logs are `job.log`, `watchdog.log` and `holder.log` in the lease directory. `finally` provides normal/exception/TERM/INT cleanup; a separate detached watchdog retries incomplete restoration every 30 seconds after owner exit. It does not rely on a shell EXIT trap. A new lease recovers the preceding active lease before proceeding. After a host reboot manually run release, inspect device identity mapping and verify; this is not a reboot supervisor.

## Original service adapter and private state

`private/holder.json` holds original argv, executable, UID, cwd, full environment, source hash, device order and provenance. Never publish this file. Every lease captures the current parent PID/start ticks/boot ID, child identities, original profile hash and GPU/process/tmux snapshot. Only this exact registered service has a stop/restart adapter. Genuine training preemption remains unsupported and fails closed; no checkpoint/resume command is invented.

The original ECHO supervisor owns one worker per visible device and uses its original singleton lock. It has no supported subset mode. Acquiring even one GPU suspends this whole four-GPU service and records all affected devices. Unknown GPU activity prevents job launch/restoration. SIGTERM is sent only after matching the original process identity and durably recording suspension intent; SIGSTOP is not used. Holder processes have no model/optimizer/RNG checkpoint.

Restoration replays the original environment/argv/cwd, verifies source hash and GPU index-to-UUID mapping, and preserves the original parent/worker supervision. Stdout/stderr go to a new lease log to preserve historical logs. The original service continues updating its normal live ECHO status file. The completed Pancancer controller is never relaunched. No external named holder supervisor is established by the records.

## Completion semantics

- `gpu_lease_released.json`: our child exited and CUDA allocation was released (or a previously restored, exactly identified holder is already running during crash recovery).
- `restoration_report.json`: written only after restoration succeeds; `original_holders_restored=true` is separate from GPU release.
- `genuine_training_jobs_restored=not_applicable_none_suspended`: no genuine training was displaced; this is not a claim of resumed training progress.
- `released.json`: completed experiment lifecycle, including all required restoration states.

Suspension intent is written before signalling. `holder-suspended.json` records verified process-tree exit. An interruption between these records still triggers conservative recovery of the same holder. Recovery is serialized, hash-checked and idempotent. Duplicate parents, changed environment/code/device ordering, unknown CUDA processes, stale heartbeat or missing workers fail closed. Failed recovery attempts are retained individually. A historical completed receipt is not a perpetual health guarantee; `verify_restoration.py` performs a fresh holder check.

Validation: nine unit tests cover PID reuse, foreign CUDA activity, live-owner rejection, profile mutation, durable intent gating, separate completion states, failed restoration, repeated release and watchdog retry. The actual exact-service restart and repeated idempotent restoration were verified separately without launching another research experiment. Future acquire/suspend cycles are implemented but have not been exercised against the live restored holder in this task.
