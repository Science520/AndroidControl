# 运行记录与复核命令

2026-12-15 UTC · [结论](REPORT.md) · [资源审计](GPU_AUDIT.md) · [原方案](../history_resume_20261215/COMMANDS.md)

在原始绝对检出目录运行。HEAD 为 `e9ceb1171a2d30eaab6ce2db2bfc8a4b66523a2b`，冻结研究文件与管理器相对该提交无受跟踪改动。原有工作区的任务状态、GPU 利用率日志及另一轮 REPORT.md 变更已保留。所有新增汇总放在本目录。原始请求、图像、预测、盲评、完整标识和日志仅保留在本地。未执行 git commit 或 git push。

## 环境与只读复核

```bash
cd /cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/chuangyi/science/AndroidControl
set -euo pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
R=experiments/data_engine/research_reassessment_2027
H=$R/history_resume_20261215
N=$R/history_dsw34193_20261215
J=$N/private
E=$J/site
V=experiments/gui_factory/resource_manager/v5_selective
D=$R/reassessment_20261215
PY=experiments/remote_a100/runtime/review-env/bin/python
G=experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python
P=$R/history_execution_20261215/private
git rev-parse HEAD
git diff --exit-code e9ceb11 -- "$R" experiments/gui_factory/resource_manager
(cd "$H" && sha256sum --quiet -c FREEZE.sha256)
sha256sum --quiet -c "$H/manager.sha256"
sha256sum --quiet -c "$N/node.sha256"
sha256sum --quiet -c "$N/registration.sha256"
(cd "$N" && sha256sum --quiet -c exploratory.sha256 && sha256sum --quiet -c SHA256SUMS)
sha256sum --quiet -c "$J/static.sha256"
python -B "$N/check_results.py"
```

CPU 使用 Python 3.13.9，管理器和 GPU 推理两个独立环境均为 3.12.12。逐秒 NVML 观测和 live 快照使用含 pynvml 的 CPU 环境。运行前由 `private/check.sh` 检查 45 个冻结文件（含 11 个本地私有文件）、5 个管理器源文件、CPU 测试文本及三组请求。全部通过。CPU 屏蔽仅作用于子 shell。

```bash
(
  export CUDA_VISIBLE_DEVICES=""
  python -Bu "$H/test_cpu.py" | diff -u "$H/cpu_tests.txt" -
  python -Bu "$H/experiment.py" verify pilot
  python -Bu "$H/experiment.py" verify full
  python -Bu "$H/experiment.py" verify confirm
)
```

## 已执行流程

以下仅用于说明完成的单次流程。当前目录已有完整输出和持续运行的 holder。不要在活动节点重复安装或启动第二份服务。

1. 原路径的只读预检发现节点登记不匹配。经逐卡切换授权，独立采集当前进程身份和设备清单到 `private/current.json`。`python -B "$N/prepare.py"` 建立隔离配置。v5 两个模块、v3 两个模块及 preflight 与原文逐字节一致。共享原 v5 账本、工厂队列锁与 v3 holder 锁。按原登记脚本摘要核对 ECHO 来源，保留计算和占空比控制，增加 UUID 限制、逐卡启动验证与日志节流。`node.sha256` 同时绑定原登记及本节点副本。`registration.sha256` 绑定新登记及交接和观测代码。
2. 在唯一 tmux 前缀下执行 `python -Bu "$N/commission.py"`、`python -Bu "$N/observer.py"`，标准输出分别进入 `private/commission.log` 和 `private/observer.log`。节点登记只写一次。只有切换检查完成后才允许申请租约。独立观测记录保留在 `private/witness.jsonl`。首轮因显存断言提前退出的日志另存 `private/commission-v1.log`。首轮未改动服务。
3. 运行 `bash "$N/phase.sh" pilot`，再用 `bash "$N/follow.sh"` 等待 pilot 成功、验证和复算，按门槛依次运行 full 和 confirm。各阶段目录排他创建，禁止覆盖、拼接、失败补跑。未扩大设备可见范围、开启模拟或优化掉断言。节点专用 [launch.sh](launch.sh) 仅调整 V 和 D 指向隔离配置，并加入 node.sha256 复核。原包装器、工作负载、计分与阈值不变。以下是三个阶段在各自门槛通过后调用的命令。

```bash
APPROVED_HISTORY_PHASE=pilot bash "$N/launch.sh" pilot
APPROVED_HISTORY_PHASE=full bash "$N/launch.sh" full
APPROVED_HISTORY_PHASE=confirm bash "$N/launch.sh" confirm
```

4. [phase.sh](phase.sh) 开启 pipefail，并立刻捕获包装器及 tee 的 PIPESTATUS。三次均为 0 和 0。每期先后运行节点 preflight、恢复后 fresh verify，在进入下一期前用 `python -Bu "$N/validate.py" "$phase"` 核查租约、GPU、请求、输出顺序和哈希，并独立复算原评分。`private/confirm.gate.json` 和 `private/confirm.decision` 由 [follow.sh](follow.sh) 在确认输出目录不存在时独占写入并 fsync。监控仅读取运行进度、错误、心跳、分配和进程状态，确认集齐备前不读取其预测或分数。
5. 每个 `private/<phase>/` 均留有 `lease`、`wrapper.log`、`progress.log`、返回码、`before.log`、`after.log`、`fresh.json`、`end-verify.json`、`validation.log`、`checksums.json`。租约目录中有 `result.json`、`restoration_report.json`、`history-verification.json`、`monitor.jsonl`、`events.jsonl`、各卡意图/回执以及 `jobs/*.log`。原始预测和包装器评分在 `$H/outputs/<phase>/`。pilot 盲包与映射位于 `$H/private/`。每期释放后执行下列两项，全部结束后再次对三份已释放租约复验。完整输出限私有目录。

```bash
LEASE=$(cat "$J/$phase/lease")
"$PY" -Bu "$E/$V/selective.py" verify "$LEASE"
"$PY" -Bu "$E/$D/preflight.py"
```

6. 验证通过后使用以下 CPU 分析。pilot 的返回键分解在本期结果可见后提出、确认前记录。其余补充分析均不更改主终点。图表与哈希为运行时快照，重新绘图可能改变 PDF 元数据。

```bash
python -B "$N/supplement.py" pilot
python -B "$N/back_check.py" pilot
python -B "$N/supplement.py" full
python -B "$N/supplement.py" confirm
python -B "$N/back_check.py" confirm
python -B "$N/export.py"
python -B "$N/handoff.py"
python -Bu "$N/snapshot.py"
```

## 证据边界

[check_results.py](check_results.py) 只读核对 77 个阶段文件摘要记录、时间门槛、生成总数、配对恒等式、独立逐卡观测、汇总和报告链接。`private/static.sha256` 另含所有已结束的本地观测及告警脚本等静态文件，按仓库根解析。`SHA256SUMS` 在本目录解析，覆盖汇总文件、脚本和私有静态清单的摘要。持续增长的服务日志、心跳、锁和共享账本不作为静态文件冻结。自动六小时监控的会话名可由 `cat "$P/watch.session"` 查看，持卡会话为 `$(cat "$J/session")-holder`。核对本次分配当前健康状况可单独运行最后一条 snapshot 命令，无需再运行生成或接管流程。

