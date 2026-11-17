# Qwen 3B download and verification complete

Repository `Qwen/Qwen2.5-VL-3B-Instruct`, pinned revision `66285546d2b821cf421d4f5eb2576359d3770cd3`.

Verified snapshot: `/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/runtime/models/qwen25_vl_3b/66285546d2b821cf421d4f5eb2576359d3770cd3`.

13 files, 7,520,918,095 bytes. Every selected LFS file matches its upstream SHA256, and every selected ordinary repository file matches its upstream Git blob hash. SHA256 was calculated for every file. The downloader verified these bytes before atomically renaming the resumable partial directory to the final snapshot. Receipt/file sizes and upstream bindings were checked again for this report; no second full weight read was required.

Verification receipt SHA256: `f0d4e057c9d432e6eb51f50b968eafcd2758532e827355a8176b34a6a37d8100`. Per-file hashes are in `SHA256SUMS`, `verified_model_receipt.json` and the snapshot's VERIFIED.json. No existing verified snapshot was overwritten. Native Hub .cache transfer metadata remains alongside the snapshot for provenance.

No quota/ENOSPC error occurred during the successful attempt. Shared filesystem remaining space is 92,159,940,231,168 bytes (83.82 TiB); available inodes 903,653,974. Personal quota remains **unknown**. Actual write/capacity/inode checks passed under the user's revised execution policy, which supersedes the old quota-attestation-only gate. Existing data and failed attempts are preserved.

No model-loading, native-processor or inference smoke test has run yet. Other models were not started: the previously requested Qwen loading smoke test still precedes the next model transfer. Sufficient shared space remains for the other pinned repositories plus 10 GiB reserve, but the actual quota is unknown and must continue to be monitored during future transfers.


## Execution and preserved evidence

Run: `run-20261114T052637Z-499086`; ac_download persistent window. Logs: `logs/download.log`, exit receipt `download.exit`. Public expected hashes and final status: `model_download_manifest.json`. Storage: `storage_before.json`, `storage_after.json`; exact code snapshot: `code_snapshot/`. Eight downloader tests passed. Two prior test-only failures and two client transfer failures remain preserved in earlier timestamped runs; successful files resumed in place. No genuine jobs, holders or existing tmux sessions were stopped or restarted.

Canonical dataset remains unchanged: checkpoint `6d37189251d73eaa51bd217f6f803b0a7525dfc0a2f108c7bddae7fa9dda36bb`, 19 approved groups / 76 instructions / 15 episodes; Task 2 rejected. No model metrics or training are claimed by this download run.

```bash
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_download
tail -n 80 /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T052637Z-499086/logs/download.log
cat /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T052637Z-499086/download.exit
cat /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T052637Z-499086/run_status.json
```
