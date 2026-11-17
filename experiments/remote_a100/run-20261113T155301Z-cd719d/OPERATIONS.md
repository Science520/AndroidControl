# Remote review and continuation commands

Run commands on the Linux remote host, in:

```bash
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
export AC_RUN_DIR="$PWD/experiments/remote_a100/run-20261113T155301Z-cd719d"
export PYTHONPATH="$PWD/src:$PWD/experiments/pilot_20"
export CUDA_VISIBLE_DEVICES=""
```

## Current review service

Project: http://127.0.0.1:8080/projects/6/data/

Use VS Code Remote SSH's Ports view to forward remote port 8080. If your Mac already uses 8080, forward it to another local port and open that port. After reconnecting, use the same remote workspace and tmux session. The transferred account credentials are at `experiments/remote_a100/runtime/review/state/credentials.json` (mode 600); open privately in your editor. No new credentials were created or printed.

The review form shows the original screenshot, current source, historical source, submitted working version, exact changes and proposals. For each of the 20 tasks:

1. Inspect all versions and the screenshot. Select `use_current_source` or `use_submitted_working_copy` only when the edited values match that version exactly. Any edits, including changing draft/submitted status, require `manual_reconciliation`.
2. Select the proposal disposition and enter your reason. For TextArea fields, use **Add** / Shift+Enter so text becomes part of the submitted annotation.
3. Select `self_review` and your decision (`approved`, `needs_review`, `needs_context`, `rejected`), then explicitly Submit. Only valid approved records can be collected.
4. Original task 2 is review task 48. Keep it rejected unless you explicitly select the rejection override and enter new evidence. All decisions, including rejection, are yours; none are prefilled.

Native unsubmitted drafts block finalization. Projects 1 and 5 are preserved; make new decisions only in Project 6. The copied server does not synchronize changes back to the Mac.

## Persistent sessions and logs

```bash
tmux ls
tmux attach -t ac_prepare:review_service
# Detach with Ctrl-b, then d. From another shell:
tmux detach-client -s ac_prepare
tmux list-panes -t ac_prepare -a -F '#S:#W pid=#{pane_pid} command=#{pane_current_command}'
ps -p 118656 -o user,pid,ppid,etime,args
tail -n 60 "$AC_RUN_DIR/logs/review_service.log"
tail -n 60 "$AC_RUN_DIR/logs/create_review.log"
cat "$AC_RUN_DIR/run_status.json"
nvidia-smi
```

`ac_prepare:review_service` intentionally stays running for human review. Finished CPU preparation jobs have recorded `.exit` files. `ac_download`, `ac_eval` and `ac_train` were not created. Never kill the tmux server; it also hosts unrelated work. tmux survives SSH disconnection and local Mac shutdown, but not remote reboot or eviction.

## Finalize after all 20 human decisions

Attach to the shell window, then run the following foreground command **inside tmux**. It refuses incomplete decisions, stale sources/working copies, missing version choices, wrong reviewer identity and unsupported rejection changes. It creates a fresh canonical checkpoint and a new `review-completed-*` directory; the present run is not overwritten.

```bash
tmux attach -t ac_prepare:0
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
export PYTHONPATH="$PWD/src:$PWD/experiments/pilot_20"
export CUDA_VISIBLE_DEVICES=""
set -o pipefail
experiments/remote_a100/runtime/review-env/bin/python -u -B \
  experiments/remote_a100/scripts/finish_review.py \
  --config experiments/remote_a100/runtime/review/config.yaml \
  --session experiments/remote_a100/runtime/review/state/pilot_reviews/source-reconciliation-20261113T160734.536019Z-d549a4 \
  2>&1 | tee "experiments/remote_a100/finish-review-$(date -u +%Y%m%dT%H%M%SZ).log"
```

No inference or training starts automatically. Inspect the resulting exclusions and approved count. A failed finalization is not permission to bypass its checks.

## Model downloads after quota confirmation

Downloader: `scripts/download_models.py`. It uses `huggingface_hub.snapshot_download` with the exact existing commits, resumes `.partial` directories, verifies upstream LFS SHA256 and Git blob hashes, records SHA256 for every selected file, then publishes a verified directory. It refuses an existing verified snapshot with mismatched hashes. Models run sequentially. Public metadata and licenses are recorded in `model_download_manifest.json`.

Before transfer, obtain an actual remaining-quota statement from the user or administrator. Required attestation JSON fields are `confirmed_by` (user or cluster_administrator), `evidence`, timezone-aware `observed_at` (within 24 hours), exact absolute `destination`, and `available_bytes`. Do not fill these fields from `df` or invent quota evidence. The destination is:

`/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/runtime/models`

Only once confirmed, create `ac_download` if an equivalent session/process does not exist. Run the downloader inside that session with `--models experiments/pilot_20/configs/models.yaml`, the destination above, `--quota-attestation` pointing to the real statement, and `--run` pointing to a **new attempt directory**. Preserve stdout/stderr with `tee`, `set -Eeuo pipefail`, and a timestamped log. The downloader itself records an immutable attempt manifest, including failure status. Metadata-only mode does not download weights.

## GPU and experiment gates

No holder has been paused, so no holder restoration command is applicable to this run. Do not run speculative restart commands. ECHO PID 39703 is not confirmed as a designated holder. Pancancer worker PIDs 87125, 89197, 90581 and 93090 use GPUs 1, 3, 2 and 0 respectively; leave them alone. Identity must be rechecked because PIDs and allocations can change.

Before future GPU work: obtain exact designated service/launch configuration and authorized allocation; preserve its full private restart state; follow cluster scheduling rules; implement verified graceful pause and exact restoration with an EXIT trap and an explicit restoration command; set CUDA_VISIBLE_DEVICES; verify actual availability. Only then can a separate inference environment and native adapter smoke tests run. Proposed inference pins are not yet installed or validated.

The old generic UI-TARS JSON prompt is not approved for a native UI-TARS condition. The official coordinate guide describes resized-image pixels for the Qwen2.5-VL architecture. Validate actual processor dimensions and native outputs on development inputs. Synthetic tests of a 0–1000 adapter do not establish that these are the native units.

Experiment 1 requires a canonical approved dataset, verified local weights, validated environment/adapters and valid GPU allocation. Experiment 2 additionally requires successful Experiment 1 and personal review of its results. Do not invent a test partition or relax matched token/image budgets silently.
