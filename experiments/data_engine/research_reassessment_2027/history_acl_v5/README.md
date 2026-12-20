# AndroidControl v5 · 历史字段与动作漏参

## 12 月 19 日四卡接续更新

[调度修订](FOUR_GPU.md)从 qfit2-1 清理完毕后生效。旧生产者 ac-v5-replication 与 ac-v5-follow 收到边界停止标记，以退出码 1 结束等待。训练、设备管理器与独立采样继续。ac-v5-wide 校验原三卡回执、训练清单与新调度脚本，接续同一账本。当前以 private/wide.log、private/flow.log、private/status.json 和 private/wide.exit 为准。不要手动删除 STOP_AFTER_PHASE。若需在交接前取消切换，可创建 private/CANCEL_WIDE，原控制器仍会完成当前批次和恢复。切换后可用原 STOP_AFTER_PHASE 机制在租约结束后停止派发。

查看两条队列和逐卡任务可执行 `python -B ../history_acl_v5_closedloop/progress_aw.py`。以下为此前主实验的阶段记录。


[中文阶段报告](REPORT.md) · [英文论文 PDF](paper/main.pdf) · [全部逐种子对照](primary/s_seed.csv) · [主实验图](paper/paired.pdf) · [原始设计分析](DESIGN.md)

本目录的 3B 比较已完成。两种训练下，历史与答案同名时仍可观察到同动作漏参。训练差为 +0.24 个百分点，95% 配对区间为 [−2.00, +2.48]。9B 复制、内部干预与额外对照均未纳入这版论文。评估复用了 562 条轨迹。

- [研究约定](LOCK.md)、[数据来源](ACCESS.md)、[门槛](FAMILIES.md)与[曝光设计](design5.py)规定比较边界。历史资料 [DESIGN.md](DESIGN.md) 对应训练前的 CPU 分析。
- [primary/](primary/) 保留 3B 阶段的总账、每张卡的恢复回执和统计结果。主目录下的同名总表可随后续阶段更新。原始示例与日志在忽略目录中。
- 运行 `bash pulse.sh` 可读当前阶段与逐卡利用率。服务器上的 `ac-v5-replication` 运行五对 9B 训练，`ac-v5-follow` 等待其退出后执行合规检查、复算与剩余预算内的任务。每个租约由原注册管理器执行，出现技术故障会停止派发。
- [独立回放](recheck.py)检查生成 token、解码和评分，[配对估计](stats5.py)报告种子及交叉区间，[第二次聚合](verify_panel.py)以整数计数检验主指标。已有主结果使用 `python -B verify_panel.py s` 可在保留私有输入的原环境复核。不要为查看状态重启队列。
- 进入本目录执行 `bash paper/build.sh` 可编译英文稿。矢量图由 `python -B paper/figure.py` 从聚合表生成。
