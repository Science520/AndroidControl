# AndroidControl 历史实验 · 2026-12-15 UTC

**本次新增生成数为 0。** 两次只读预检均在设备身份校验处返回 1。当前实例 dsw-34193… 与 [登记环境](../../../gui_factory/environment_report.md) dsw-35068… 的四张 A100 均无 UUID 交集。仅靠 0–3 的相同索引无法证明是原分配。当前命名空间无匹配的 ECHO 父进程，旧心跳对应的四个工作进程均不可见，最后心跳在 2026-12-02 14:32:31 UTC。未找到可重连的原 tmux 会话。对原实例的单次限定范围调度状态查询返回 HTTP 403，无法确定原实例是否仍在运行。

v5 分配表为空，8 个既有 v5 租约均有恢复记录，未发现未完成的挂起意图。当前每卡仅约 7.3 GiB 可用，各有一个稳定的 73,578 MiB CUDA 上下文，归属未经验证。未改登记信息、进程或其他作业。没有本次租约、挂起、恢复或恢复回执。表中“不可见”仅针对当前进程命名空间。原 ECHO 的运行状态仍未知。

|卡|登记 UUID 前缀|实测 UUID 前缀|分配作业|利用率范围|未分配时 ECHO 验证|遥测缺口 / 0%|最终与恢复|
|---|---|---|---:|---:|---:|---|---|
|0|85ad0f3d|9d2c57ef|0|69–78%|0/13|0 / 0|不可见，未挂起|
|1|2c2a579c|03872b04|0|67–78%|0/13|0 / 0|不可见，未挂起|
|2|f88cf351|8fcec188|0|68–78%|0/13|0 / 0|不可见，未挂起|
|3|ba0fee6a|19330757|0|68–79%|0/13|0 / 0|不可见，未挂起|

[只读采样表](gpu_audit.csv) 来自 13:10:18–13:11:18 UTC 的 13 次采样，间隔约 5 秒。这些是租约前实测值，不能替代运行期的 v5 监控。

## 实验状态

[各阶段记录](phases.csv) 中 pilot 因预检失败未运行，full 缺少有效 pilot，confirm 缺少前两阶段的成功记录和正向 R−U 点估计。没有查看确认集模型输出。未运行 detail。无生成时长、峰值显存、试验盲审包或新分数。R−U、Full−R、可加性、独立复验效果、启动保护条件均无法检验。五个百分点的效应仍未确定。**暂缓更强模型复验。**

HEAD 为 e9ceb1171a2d30eaab6ce2db2bfc8a4b66523a2b。相关代码没有跟踪文件差异。45 项冻结校验（含 11 个私有文件）、5 项资源管理器校验、CPU 参考测试、6,210 次历史提示长度检查、三个阶段的权重与图像校验都通过。三组请求每个种子分别有 1,106、553、10,000 个唯一 ID。553 个中途状态来自 130 个任务，含 552 个不同的图像哈希，同一任务的重复画面保留原状态 ID。完整前缀长度为 1–23，229 个状态超过原生三步窗口。R 比 U 长三个 token。

[归档基线表](archived_baselines.csv) 和 [归档论文图](archived_baselines.pdf) 仅来自 [已冻结的历史验证集](../history_resume_20261215/AUDIT.md)。CPU 重新计算了历史结果和 10,000 次按任务配对的 bootstrap。历史 D、N、I2 的中途一致率分别为 50.63%、31.16%、62.03%。没有执行真实应用操作。

> In an archived analysis of 553 later AndroidControl states across three training seeds, omitting the history field increased next-action agreement by 19.47 percentage points relative to a literal “none” (95% paired episode bootstrap interval 14.70–24.45). The effect of explicitly disclosing prior progress remains unmeasured. These offline proposals cannot establish task resets or completion.

## 每六小时检查

当前实例上的独立 tmux 监控按启动时的四个 UUID 采样。每轮 7 次，间隔 5 秒。同一张卡连续 7 次为 0% 才通过 Gmail 合并发送一封告警，仅包含索引和 UTC 时间。不对无数据、设备更换或短暂低谷发出 0% 告警。监控只读，不操作进程。首轮 13:11:27–13:11:57 数据完整，无持续 0%。Gmail 发件账户已验证，发送流程用模拟调用测试，未发测试邮件。依赖当前实例、tmux 会话和 Gmail 连接持续可用，不能覆盖不可访问的原实例。若投递需要交互或返回失败，记录私有日志，不自动重发。

[命令与检查](COMMANDS.md) · [校验清单](SHA256SUMS)
