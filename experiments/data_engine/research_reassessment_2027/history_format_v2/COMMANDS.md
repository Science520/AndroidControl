# 服务器执行记录

从 AndroidControl 根目录执行。当前结果使用原机的私有输入、注册信息和本地离线环境。以下为本轮执行记录。已完成阶段只做校验，勿重复启动。

```bash
umask 077
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
R=experiments/data_engine/research_reassessment_2027
A=$R/history_transfer_20261216
F=$R/history_format_v2
P=$F/private
python -B "$P/control/launcher.py" status
tail -n 12 "$P/flow.log"
tmux has-session -t '=ac-history-v2-flow'
```

原附件的外层 Codex 入口为可选项，当前直接在服务器运行实验控制器。复用附件的状态与停止接口、提示摘要和 12 小时起算时间。实验独立于 SSH。外层不再启动第二个 Codex。只读初查见私有 initial.sh 和 initial.log，包含历史摘要、旧结果、现场预检与快照。先启动独立观察，再预处理。

```bash
tmux new-session -d -s ac-history-v2-observe "umask 077; python -Bu $F/witness.py > $P/observer.log 2>&1"
python -Bu "$F/rebuild.py"
bash "$F/offline.sh" 3 old.py 3
bash "$F/offline.sh" 9 old.py 9
python -Bu "$F/v2.py"
bash "$F/offline.sh" 3 prepare.py C3 B3
bash "$F/offline.sh" 9 prepare.py dev1 dev2 dev3
bash "$F/offline.sh" 9 token_check.py
bash "$F/start.sh"
python -Bu "$F/tests.py"
python -Bu "$F/seal.py"
```

start.sh 创建单一持锁进程和独立心跳读取进程。首次启动在 go.json 之前仅准备。seal.py 固化程序、输入、运行时依赖、分支和测试。cycle.py 每次通过登记的 selective.py run 执行，原控制器及看门狗负责逐卡交还。失败先检查已有租约、恢复回执及共享账本，未完成恢复时禁用新作业。按需安全停机用 `python -B "$P/control/launcher.py" stop`。有未完成作业时禁止重复启动。只有确认已安全释放、原进程已退出且仍在预算内，才可用 `bash "$F/start.sh"` 重接已验证成果。遇到 STOP_AFTER_PHASE 保持停止。状态为 DONE 时不要重启。

```bash
(cd "$F" && sha256sum --quiet -c SHA256SUMS)
sha256sum --quiet -c "$P/archive.sha256"
python -B "$P/control/launcher.py" status
```
