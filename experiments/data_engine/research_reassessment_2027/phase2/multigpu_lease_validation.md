# Multi-GPU lease validation (Phase 2)

**Result: validated for use.** The v3 controller is unchanged (`lease.py` SHA-256 `3cde2dc0…`, `holders.py` `124d8de4…`, identical to the hashes recorded in the 19 November leases). Multi-GPU use is provided by a separate adapter, `experiments/gui_factory/resource_manager/v4_multigpu/multi_child.py`.

## Audit of v3

| Capability | v3 |
|---|---|
| One lease covering several GPU UUIDs | Partly. It suspends the holder on all four GPUs and records them as `affected_gpu_uuids`, but leases one GPU to the job |
| Several independently assigned children | No. One child, one `child.json` |
| Per-child GPU visibility | Only for the single child (`CUDA_VISIBLE_DEVICES` = one UUID) |
| Per-GPU memory budgets | No. `--memory-gib` is recorded, not enforced |
| Concurrent process monitoring | No |
| Termination of only lease-owned children | Yes for the child itself (identity-checked SIGTERM). Grandchildren are not tracked; if one keeps a CUDA context, restoration refuses and retries, so it fails closed |
| One atomic restoration of the holder | Yes: single supervisor relaunch, hash-checked, idempotent, serialised by a lock, with a detached watchdog |

## Design of the adapter

The adapter runs **as the single child of an ordinary v3 lease**. Capture, suspension, restoration, watchdog and verification stay entirely in v3. The adapter:

- reads the lease manifest (hash-checked) and only uses GPUs listed in `affected_gpu_uuids`;
- starts each job with exactly one GPU visible, in its own process group, set to die if the adapter dies;
- refuses a GPU that is not idle before launch, and never signals anything it did not start;
- runs several jobs on one GPU one after another;
- samples per-GPU memory, utilisation and process ownership; stops its own job on a memory-budget breach, extra compute processes, or a compute process on a leased GPU with no job assigned;
- writes per-job identity, GPU UUID, exit status, timeout flag, runtime and peak memory into `multi_child/` in the lease directory;
- exits only when every job's process group is gone.

Per-GPU memory budgets are enforced by observation and termination, not by a hard cap.

## Synthetic lifecycle tests (CPU only, fake lease, fake GPU state)

`v4_multigpu/test_multi_child.py`: 13 of 13 pass. The existing `v3/test_restoration.py`: 9 of 9 pass.

| Required test | Covered by | Result |
|---|---|---|
| One child on one GPU | test 1 | pass |
| Several children on different GPUs, concurrent, each seeing only its own | test 2 | pass |
| Partial child failure | test 3 | pass: others finish, adapter exits non-zero |
| Timeout | test 4 | pass: only that job is killed |
| Queue on one GPU | test 5 | pass |
| Controller terminates the adapter (lease timeout path) | tests 6, 6b | pass: whole process groups gone, including grandchildren |
| Adapter crash | test 7 | pass: jobs die with it |
| Genuine-workload protection | test 8 | pass: GPU with a foreign process is refused, the foreign process is never signalled, other GPUs proceed |
| GPU outside the lease, tampered manifest | tests 9, 11 | pass: refused |
| Memory budget, stray process on an unassigned leased GPU | tests 10, 12 | pass: only our jobs stopped |
| Watchdog retry, duplicate restoration prevention, foreign CUDA never signalled, PID reuse | v3 suite | pass |

Test 8 uses a stand-in process. Nothing was tested against a real Pancancer job, and no preemption logic for genuine workloads exists or was added.

## Live tests on the real holder

| Lease | What ran | Outcome |
|---|---|---|
| `multigpu-validation-20261125a` | GPU 0: CUDA probe, then a job that exits 3, then a job with a 25 s timeout. GPUs 1–3: three LoRA smoke runs | All behaved as specified. 18 GPU samples: none shows a process on an unassigned GPU or two processes on one GPU. Lease exit code 1 (the deliberate failures). Holder restored, `verify_restoration.py` passed. Holder down 09:36:29–09:38:24 |
| `multigpu-validation-20261125b-ownercrash` | Four CUDA sleep jobs; I then sent SIGKILL to the lease owner | The existing watchdog restored the holder 25 s later (09:39:40 → 09:40:05). All our jobs gone. Verification passed |

One finding from the second test: when the owner died, the tmux pane closed and the adapter received SIGHUP, which it did not handle, so it left no final `result.json` (the jobs still died and restoration succeeded). The adapter now treats SIGHUP like SIGTERM, with a test (6b). That fix was made after the live test and has not been re-exercised live.

## Not covered

- Host reboot during a lease (v3 documents this as manual recovery).
- A job that deliberately detaches from its process group and ignores the parent-death signal.
- Hard per-GPU memory caps.
- A real foreign GPU workload arriving mid-lease (simulated only).

## First production use

`masked-input-seed1-20261125`: eight jobs on four GPUs under one lease. See `gpu_restoration_report.md`.
