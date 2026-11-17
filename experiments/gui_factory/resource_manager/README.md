# GPU leases v1

This implementation safely leases idle visible GPUs. **Busy-workload preemption is deliberately unavailable until an application-specific checkpoint/controller adapter has been validated.** A shell command and process environment are not sufficient evidence of a resumable training checkpoint. No original job is stopped by this version.

The current audit exposes four A100s, not five. All four were idle. Original workload lists are empty for the first experiments, so restoration means verified exit of our CUDA context and return to the observed idle allocation. No dummy holder is restored.

`capture_original_state.py DIRECTORY` writes a private mode0600/0400 snapshot in a mode0700 directory. It records visible UUIDs, utilization/memory, GPU PIDs, readable process identities/commands/cwd/UID/environment and tmux panes. Unknown controller/checkpoint/progress fields remain explicitly unverified. Snapshots may contain secrets; do not publish them.

`acquire_gpu_lease.py --directory NEW_DIRECTORY --memory-gib 24 --timeout 3600 -- COMMAND...` owns the entire command lifetime. It coordinates with existing factory workers' global and per-UUID file locks, captures the original state, rechecks idle allocation, writes an immutable hash-checked lease, and launches a registered child with CUDA_VISIBLE_DEVICES set to the leased UUID. Estimates are records, not enforced memory caps. Runtime limit is enforced. External schedulers/processes that ignore these locks remain outside this cooperative lease manager.

`release_gpu_lease.py DIRECTORY` and `restore_original_tasks.py DIRECTORY` are idempotent recovery commands. They refuse to act while the owner is live; after owner exit they terminate only a registered child with matching PID, start ticks and boot ID. They never kill an unknown CUDA process. Busy manifests without approved adapters fail closed.

`verify_restoration.py DIRECTORY` verifies no GPU compute processes,<=64MiB memory and0% utilization on the leased device. A normal job uses finally cleanup; run_training.sh also installs an EXIT trap. A separate detached watchdog handles abrupt owner death, and the registered-exec handshake prevents CUDA work before child identity is persisted. Persistent tmux provides disconnect survival; watchdog is a separate process in that remote environment, not a host-reboot supervisor. After host reboot, inspect immutable manifests and run recovery before new jobs.

Six unit tests cover PID reuse, idle/busy/memory/utilization guards, immutable records and refusal of unsupported restoration. Real lifecycle and owner-crash tests used only short CPU children and verified watchdog cleanup; no dummy CUDA workload was created. The first real CUDA restoration is verified separately after the smoke run.

Future busy adapters must independently verify controller ownership, checkpoint completion and file hashes, optimizer/scheduler/RNG persistence, stop via the controller, memory release, restart on original GPU/configuration, watchdog/supervisor relationships, absence of duplicates, and increasing real training progress. Generic SIGSTOP/SIGKILL or an invented resume command is not an implementation of these requirements.
