# Persistent operations and gated continuation

```bash
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_prepare
# Or inspect metadata/download shell:
/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_download
# Detach with Ctrl-b then d.
/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux list-panes -a -F '#S:#W pid=#{pane_pid} command=#{pane_current_command}'
tail -n 80 /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T045025Z-47df2e/logs/finalization.log
tail -n 80 /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T045025Z-47df2e/logs/dataset.log
tail -n 80 /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T045025Z-47df2e/logs/model_metadata.log
cat /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl/experiments/remote_a100/run-20261114T045025Z-47df2e/run_status.json
```

All completed jobs have .exit files; their job windows have exited. The sessions survive SSH/VS Code disconnection and Mac shutdown, but not remote reboot/eviction. No active model transfer, inference or training is running.

Canonical finalization is complete. Do not rerun it merely to download models; use checkpoint `6d37189251d73eaa51bd217f6f803b0a7525dfc0a2f108c7bddae7fa9dda36bb` and reverify its seal and the sealed dataset. Preserve prior runs and this directory.

Quota statement must come from real current user/administrator evidence and include confirmed_by (user or cluster_administrator), evidence, observed_at (timezone-aware, within 24 hours), destination (exact models path), available_bytes. Include all applicable user/group/fileset restrictions; shared df values are not quota. Never fill an attestation from the free filesystem value.

The existing downloader interface is:

```text
python experiments/remote_a100/scripts/download_models.py --models <one-model YAML with existing pinned revision> --destination <absolute runtime/models path> --run <new timestamped attempt directory> --quota-attestation <real quota statement JSON>
```

Run only after quota passes, in ac_download using set -Eeuo pipefail, timestamped log, PID and EXIT status trap. Start Qwen 3B alone; do not download the next model before its verified native model-loading smoke test. Do not use GPU for the transfer. The current metadata-only invocation is preserved in run_metadata.sh and transfers no weights.

Subsequent GPU work must first recheck the current controller/worker/holder identities, checkpoint and supervisor behavior, allocation, and exact restore procedures. Do not use stale historical PIDs or start a substitute holder. Training remains unapproved and scientifically gated; do not launch it from these operations notes.
