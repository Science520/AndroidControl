# AndroidControl ACL 2027: canonical dataset finalized; quota evidence required

Run `run-20261114T045025Z-47df2e`. Official finalization and all completed CPU preparation checks exited 0 in persistent remote tmux. **19 approved groups / 76 instructions from 15 episodes** are ready as a sealed evaluation dataset. Original Task 2 remains rejected. Downloads and model experiments are blocked by the required storage quota gate.

## Canonical annotation and dataset

- Checkpoint ID: `6d37189251d73eaa51bd217f6f803b0a7525dfc0a2f108c7bddae7fa9dda36bb`.
- Checkpoint: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/runtime/review/checkpoints/checkpoint-20261114T045045.504734Z-0a197b`.
- Decisions: 20 reviewed; **19 approved, 1 rejected, 0 needs_review, 0 needs_context**. Rejected Task 2 is excluded; synthetic projects are excluded.
- All reviews are submitted self_review by the original annotator. Source-version choices and source/review/proof hashes verify. All 20 review screenshots and all 19 exported screenshot hashes verify. Text/provenance/semantic/geometry checks pass for all 19 core groups.
- Dataset ID: `78d0c1f0297e1674564c5482c878771ac3a19ea60e5149de4ee3341b9ca48816`. Dataset artifact ID: `13afcb81ab3d6e2dbb974b7df0e6282ce0fd71d78b2a71ad9c2adfc9fb2268cb`.
- The existing approved-only collector used the **new** checkpoint. `dataset/` contains model_inputs.jsonl, groups.evaluator_only.jsonl, ground_truth.evaluator_only.jsonl, dataset_manifest.json, image files and a verified artifact seal.
- Only screenshot plus one current instruction reaches the inference backend. Bookkeeping IDs are not included in the model prompt; target information and all other variants remain evaluator-only.
- No annotations changed during finalization; stable fingerprints of Projects 1/5/6 are identical before/after. Existing checkpoint and backup artifacts were preserved; the official latest-checkpoint pointer and session receipt advanced normally.

Details: [annotation finalization](annotation_finalization_report.md), [dataset eligibility](dataset_eligibility_report.md), `dataset_verification.json`, `review_preflight.json`, and the official output `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/review-completed-20261114T045049.848086Z-fe24c6`.

## Storage and models

The exact destination is GPFS, with 92,190,697,062,400 shared available bytes and 903,898,836 available inodes at the recorded check. The parent /cpfs01/projects-HDD path reports container overlay storage and is not appropriate evidence for this destination. The actual write probe passes. **No user/group/fileset quota is verified**: quota utilities are unavailable, including standard GPFS client locations. No quota statement was invented from df.

Required remaining quota including 10 GiB reserve: **18,258,336,335 bytes (17.00 GiB) for Qwen 3B first**, or **77,031,165,118 bytes (71.74 GiB) for all four**. Administrator evidence with an observation timestamp and applicable quota limits/remaining bytes is needed before downloading.

Pinned public metadata and upstream expected per-file LFS SHA256/Git blob hashes were refreshed with the existing downloader's metadata-only mode in ac_download:

| Model | Revision | Selected repository bytes |
|---|---|---:|
| qwen25_vl_3b | `66285546d2b821cf421d4f5eb2576359d3770cd3` | 7,520,918,095 |
| qwen25_vl_7b | `cc594898137f460bfe9f0759e9844b3ce807cfb5` | 16,595,979,762 |
| smolvlm2_2p2b | `be92141c8d0ceb98596a923c308ac2bbb4a7c466` | 8,992,153,965 |
| uitars15_7b | `683d002dd99d8f95104d31e70391a39348857f4e` | 33,184,695,056 |

No weights, processor assets or tokenizer files were downloaded. No local weight hash manifest or loading success is claimed. `model_download_manifest.json` records upstream expected hashes, not verified local files. Models downloaded: **none**. Models loaded: **none**. Models completing inference: **none**. All requested metrics: **not computed**. No prediction files or fabricated metrics were created.

Details: [storage report](storage_report.md), [model verification](model_verification_report.md), [inference readiness](inference_readiness_report.md), [model comparison status](model_comparison.md).

## GPU allocation and restoration

Four A100 80GB devices are visible. Genuine pancancer workers and their controller, plus the original ECHO artificial-load holder, were identified read-only. Private launch/environment evidence and redacted process inventories were preserved. Existing holder parent/worker states are T (already suspended by the pancancer controller); this run did not cause or change that suspension.

**No GPU process, training job, holder, or existing tmux session was stopped, paused, restarted or killed. No AndroidControl CUDA workload was launched.** Restoration is therefore not applicable to this run; no restoration success is claimed. Host nvidia-smi PID and container namespace differences remain a reason to recheck exact identity before any future stop. Current process states and GPU memory/utilization are recorded. Scheduler clients are absent; no GPU allocation gate was bypassed or exercised.

Details: [GPU process and restoration report](gpu_process_and_restoration_report.md), `gpu_inventory.json`, `gpu_process_state_verification.json`, `process_identity_final_check.json`.

## Training decision

No training launched. Three seeds (13, 37, 71) yield small episode-isolated splits: train/validation/test group counts 12/3/4, 12/3/4 and 13/3/3. These are exploratory feasibility partitions, not evidence of statistical power. Four sampling strategies have equal example counts but do not yet meet matched image exposure and token/optimizer budgets. With quartet preservation and only four unique variants per image, exact per-image exposure can collapse the arms into identical samples. Do not run the unmatched comparison; a defensible design and user confirmation are still required after zero-shot evaluation.

Details: [training status](training_status.md), `training_feasibility.json`.

## Preservation, operations and remaining work

Consistent SQLite backup: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T045025Z-47df2e/private/label_studio.sqlite3.backup`. SHA256: `a2c8ca297ca25c3fcba32e95fdbc0833d552423f26973ad1c2be051acc62b0b7`. SQLite integrity is ok; backup owner/group/mode are preserved inside an owner-only directory. No passwords, tokens or complete environments were printed.

All long operations ran in remote tmux and have timestamped logs, runner PIDs and exit statuses. Existing ac_prepare/review_service and clinical panes remain; ac_download contains its persistent shell. No evaluation/training/restore sessions were needed because those workloads did not launch. [OPERATIONS.md](OPERATIONS.md) contains exact attach/log commands.

Immediate required input: current administrator quota evidence for the exact model destination. After it passes, use a new append-only download attempt: Qwen 3B first, upstream/local file verification, separate inference environment and native loading/adapter smoke tests, then sequential next models. Revalidate GPU allocation and current process/checkpoint identities before any interruption, preserve exact restoration procedures, run real zero-shot evaluation, and verify restoration of anything actually stopped. Never bypass these pending gates.
