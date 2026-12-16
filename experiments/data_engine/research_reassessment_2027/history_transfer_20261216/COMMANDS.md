# AndroidControl 实验记录和复核

以下命令从 AndroidControl 仓库根目录运行。历史执行记录用于审计，已有输出时不要重复启动。私有清单与原始数据均保留在服务器上。日期和日志为 UTC。

## 只读检查

```bash
set -euo pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
R=experiments/data_engine/research_reassessment_2027
A=$R/history_transfer_20261216
J=$A/private
N=$R/history_dsw34193_20261215
H=$R/history_resume_20261215
E=$N/private/site
V=$E/experiments/gui_factory/resource_manager/v5_selective
D=$E/$R/reassessment_20261215
PY=experiments/remote_a100/runtime/review-env/bin/python
G=experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python
git rev-parse HEAD
git diff --exit-code d8dff72 -- "$R" experiments/gui_factory/resource_manager
(cd "$H" && sha256sum --quiet -c FREEZE.sha256)
(cd "$N" && sha256sum --quiet -c SHA256SUMS && sha256sum --quiet -c exploratory.sha256)
for f in "$N"/{node,registration}.sha256 "$H/manager.sha256" "$N/private/static.sha256"; do
  sha256sum --quiet -c "$f"
done
python -B "$N/check_results.py"
sha256sum --quiet -c "$A/FREEZE.sha256"
(cd "$A" && sha256sum --quiet -c SHA256SUMS)
```

基线 d8dff725a6b0b472914869b168e132d3b8319b65。无后续提交或研究目录内的受跟踪改动。核查本次任务之前的新增租约及研究数据目录，仅发现原有服务追加日志。旧实验 77 项阶段摘要与 34,977 条记录复核通过。冻结目录和既有节点登记保持原样。

## 采样、输入和启动记录

```bash
S=$(cat "$J/session")
tmux new-session -d -s "$S-watch" "umask 077; python -Bu $A/witness.py > $J/observer.log 2>&1"
"$PY" -Bu "$D/preflight.py" > "$J/preflight.log" 2>&1
python -Bu "$N/snapshot.py" > "$J/before.json"
python -Bu "$A/pool.py" > "$J/pool.log" 2>&1
python -Bu "$A/design.py" > "$J/design.log" 2>&1
(
  export CUDA_VISIBLE_DEVICES="" PYTHONPATH=experiments/gui_factory/learning-20261117-v2/deps
  export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false PYTHONNOUSERSITE=1
  "$G" -Bu "$A/bind.py" A B3
) > "$J/render.log" 2>&1
python -Bu "$A/test_cpu.py" > "$J/tests.log" 2>&1
sha256sum --quiet -c "$A/FREEZE.sha256"
tmux new-session -d -s "$S-A" "umask 077; bash $A/start.sh > $J/bootstrap.log 2>&1"
tmux new-session -d -s "$S-gate" "umask 077; bash $A/pass.sh"
```

[pool.py](pool.py) 复用原采样逻辑，把原写入操作替换为内存中的逐项比对并返回有序列表。检查严格前缀和所有新起点、中断点的图像哈希。原始标签与输入分开存放。B 仅准备输入，不在门槛前统计目标或生成结果。3B 使用冻结协议及原适配器校验值。每个绑定记录包含不透明 ID、原图 SHA-256、原文及聊天前缀摘要、完整输入 token、图像网格和预处理张量摘要。每个视觉张量在使用时再次校验。对所有首臂和每百条的全部臂核对处理器输出。每组七个独立的文本序列对应同一幅图，逐组确认像素完全相同，再广播原始单图编码器的输出。各批左填充，解码前检查生成序列前缀，按各行首个终止符截取后缀并验证剩余部分仅为填充。

[冻结清单](FREEZE.sha256) 在首次推理前写入并设为只读，含 45 项。覆盖 [计划](PLAN.md)、[测试记录](tests.txt)、[提示与解码](design.json)、两组输入、所有作业规格、统计代码、原方案及节点校验清单。下载工具、实时查看脚本、额外合成测试、独立后缀复查和汇报代码不参与门槛计算，列于末次校验清单。[test_pairing.py](test_pairing.py) 只用构造数据辅助检查配对交互项。

## 逐卡验收与统计

[launch.sh](launch.sh) 依次检查环境、清单、阶段权限、现场预检和独立采样。v5 独占启动并保留看门狗。阶段目录为排他创建，`private/<phase>/lease` 指向完整租约，`wrapper.log` 记录外层日志，`v5.exit` 和 `driver.exit` 分别保留真实状态。释放后两次运行 `"$PY" -Bu "$V/selective.py" verify "$lease"`，复查 preflight，再逐卡核验三次现场状态。[audit_gpu.py](audit_gpu.py) 检查监督进程、分配、作业身份、暂停意图、恢复回执、严格检查与观察覆盖。旧六小时监控独立运行。

```bash
python -Bu "$A/progress.py" A 60
python -B "$A/monitor.py" A
```

运行时仅检查进度、心跳和遥测。所有 A 作业成功且恢复通过后，start.sh 才自动执行 `python -Bu "$A/stats.py" A`。原评分器和独立实现以不同顺序重新关联输出，比较每条记录的动作与一致性。两次计算主对比和 H−R2 的区间，分别使用重抽样下标和同一批下标的频次矩阵。门槛记录独占写入、同步落盘并设为只读。不得重跑覆盖。pass.sh 等待完整成功的返回码与通过记录，再由 official.py 复查门槛和容量。

## Gate A 以后的执行记录

仅在 Gate A 通过且摘要与证据相符时，下载 [Qwen/Qwen3.5-9B 固定版本](https://huggingface.co/Qwen/Qwen3.5-9B/tree/c202236235762e1c871ad0ccb60c8ee5ba337b9a)。[official.py](official.py) 检查本账户可用空间、单文件上限和 25 GiB 同盘临时分配，读取官方模型元数据、索引与配置。原站直连超时，初始环境代理和 Xet 下载缓慢。保留已取得的前缀和可恢复的分段，最终使用节点配置的 hf-mirror.com 直连续传。`direct.sh` 清除代理变量和令牌，`direct.py` 禁用环境代理，逐个校验 4 MiB 范围、长度和分片的官方 LFS SHA-256。每片独占写入，校验通过后原子重命名。官方索引须恰好引用这四个分片，所有文件须匹配上游摘要和长度。没有加载镜像仓库代码。

以下是成功路径的命令记录，依赖原节点私有输入和软件环境。不要在已有任务或产物上重复启动。已完成的 A 独立用原环境再解码一次。

```bash
(
  export CUDA_VISIBLE_DEVICES="" PYTHONPATH=experiments/gui_factory/learning-20261117-v2/deps
  export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false PYTHONNOUSERSITE=1
  "$G" -Bu "$A/recheck.py" A
)
python -Bu "$A/test_pairing.py"
python -Bu "$A/format_analysis.py" A
python -Bu "$A/report.py"
python -m venv --system-site-packages "$J/env"
"$J/env/bin/python" -m pip install --index-url https://pypi.org/simple --only-binary=:all: \
  regex==2026.1.15 transformers==5.4.0 accelerate==1.13.0
bash "$A/cpu9.sh" inspect9.py
bash "$A/cpu9.sh" ready.py runtime
bash "$A/cpu9.sh" bind.py dev
python -Bu "$A/specialize.py"
bash "$A/cpu9.sh" ready.py verify dev
python -Bu "$A/dev_review.py" test
sha256sum --quiet -c "$A/adapter.sha256"
sha256sum --quiet -c "$A/direct.sha256"
tmux new-session -d -s "$S-hub"  "umask 077; bash $A/direct.sh 123 12"
tmux new-session -d -s "$S-hub4" "umask 077; bash $A/direct.sh 4 4"
# Signal once the prior HTTP clients have released ownership of the same blocks.
touch "$J/direct-start"
# There is only one supervisor. The live instance preceded the switch to direct HTTPS.
tmux new-session -d -s "$S-flow" "umask 077; python -Bu $A/supervise.py > $J/flow.log 2>&1; echo \$? > $J/flow.exit"
python -Bu "$A/status.py"
```

[运行环境](runtime.json) 使用独立 venv，复用节点预装的 Torch 和 CUDA。仅在 9B 进程树中预载基础环境的 libstdc++.so.6 解决 CXXABI 不兼容。9B 处理器在开发阶段提供了图像模态位置张量 `mm_token_type_ids`。冻结的通用加载入口未传递此张量，因此在任何 9B 推理前由 [specialize.py](specialize.py) 派生另一个入口并单独封存 [差异](modality.diff) 和 [校验清单](adapter.sha256)。作业规格与冻结版本仅入口不同，逐项断言等价。评分、门槛、图像、提示、分组、解码和 GPU 规则未变。两种模板均禁用思考。以处理器直接输出核验 480 个请求的输入 ID、网格、像素、模态位置和生成起点。竖屏与横屏标记测试覆盖左上、中心、右下及越界输入。

[supervise.py](supervise.py) 在四片齐备后调用 [transfer.sh](transfer.sh)。后者复验快照并按阶段生成只读清单。开发集启动 `launch9.sh dev dev`，先做五次预热，再运行 480 个单条输入。恢复核验后运行 `development9.py` 封存开发判定，`recheck9.py dev` 独立重解码。共同接口的门槛决定是否允许 B。通过时先按开发实测时间作预算，绑定 B9 输入。随后以 `launch.sh B3 B3` 和 `launch9.sh B9 B9` 分阶段运行。只有两阶段全部完成且恢复核验通过才允许 `stats9.py B` 解封统计。各阶段稽核以独立文件和退出码为准，失败不拼接其他尝试。

## 本次结束点和复查

开发门槛未通过。`flow.exit` 为 0 表示监督程序已按门槛规定结束。未运行 forecast、B9 绑定、任何 B 作业或两系统比较。以下为开发集诊断和验收记录。`dev_review.py` 核对原始决策，`turn_review.py` 只对已保存的开发后缀进行首轮边界事后诊断，并在运行前后保持原决策摘要不变。两者都不启动推理。

```bash
python -Bu "$A/dev_review.py"
bash "$A/cpu9.sh" turn_review.py
python -Bu "$A/report.py"
for f in FREEZE adapter direct dev; do sha256sum --quiet -c "$A/$f.sha256"; done
for phase in A dev; do
  "$PY" -Bu "$V/selective.py" verify "$(cat "$J/$phase/lease")" > "$J/$phase/end.json"
done
"$PY" -Bu "$D/preflight.py" > "$J/end_preflight.log" 2>&1
python -Bu "$N/snapshot.py" > "$J/signoff.json"
cp "$J/signoff.json" "$A/final.json"
# Only the additional witness of this study reads this file.
touch "$J/witness.stop"
sleep 2
python -Bu "$A/holder_audit.py"
python -Bu "$A/verify_study.py"
```

[verify_study.py](verify_study.py) 只读复查完整的 A、开发记录摘要和门槛、最终恢复证据、CSV 和报告链接。用独立解析器按轨迹重建七组正确性矩阵，逐次生成自助抽样的重数，复算逐臂、整体和子集区间。无需访问任何 B 结果或使用 GPU。[收尾测试](verification.txt) 与 [首次推理前测试](tests.txt) 分开记载。`private/closing.sha256` 记录额外的私有日志和凭证，只在原节点使用。最终根目录摘要以内层相对路径书写。

```bash
python -Bu "$A/verify_study.py"
sha256sum --quiet -c "$J/closing.sha256"
(cd "$A" && sha256sum --quiet -c SHA256SUMS)
```
