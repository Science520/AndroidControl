# AndroidControl · 日志字段和动作漏参

[英文论文](paper/main.pdf) · [论文源码](paper/main.tex) · [审计核对](REVIEW.md) · [三组实验设计](LOCK.md) · [输入哈希](manifest.json)

[完结审计](POSTRUN_AUDIT.md) · [主检验](primary.csv) · [结果摘要](FINAL.md) · [Claude 英文复核提示词](CLAUDE_POSTRUN_PROMPT.md)

## 服务器运行情况

2026-12-20 14:54 UTC，驱动正常退出，14 波 55 个任务全部完成并核验恢复，四卡已交还原 holder。三组实验新增 90,000 次训练曝光、329,300 次生成，实际计费 42.7363 GPU 小时。以下只读命令可查看结案状态。关闭后的心跳年龄表示距最后记录的时间。

    cd AndroidControl/experiments/data_engine/research_reassessment_2027/history_acl_v6
    python -B progress6.py

|阶段|模型与面板|训练曝光|生成|
|---|---|---:|---:|
|字段扩展|20 个原 3B 适配器，C 与 N，要求 event|0|79,440|
|共享检查点|5 种子 × 完整、同名类型、异名类型，C 与 N|90,000|194,460|
|面板复制|20 个原 3B 适配器，277 条新轨迹 R|0|55,400|

之前的 496,208 曝光、373,360 推理、103.043 GPU 小时另计，闭环预留 1,040 次请求及 3.5 GPU 小时。新增预算采用保守取整，按任务超时预留再按实际租约时长结算。累计上限为 600,000 曝光、900,000 推理、190 GPU 小时。

## 结果和复核

- 公开复算可在本目录运行 python -B audit_final_stats.py。独立复核方法、结果与证据边界见 [POSTRUN_AUDIT.md](POSTRUN_AUDIT.md)。

- 以本目录的合并论文为准。早期 v4 和 v5 论文保留作阶段快照，避免作为两篇独立结果重复计算。当前 PDF 的结果边界见正文。driver 已生成 FINAL.md、primary.csv、contrasts.csv、rates.csv、gates.csv、decision.json、restoration.json，并通过 publish.py 更新论文。driver.exit 等于 0 表示整条管线正常结束。
- 原分析复核可在本目录执行 python -B audit.py、python -B diagnostics.py 和 python -B decomposition.py。权重计算使用 bash offline5.sh drift.py。数据和检查点只读，原始输出不离开私有工作区。
- 运行 python -B validate.py 可检查冻结输入、实际论文和一次隔离的表格排版。临时排版数据只在私有临时目录中使用。运行中的控制器不要重复启动。需要手工安全停调时，在本目录创建 private/STOP_AFTER_PHASE，已获租约的工作由原控制器正常收尾。
- 诊断表 logit.csv 使用整组成对种子和屏幕重采样。copies.csv 是完全相同的 JSON 串和未出现动作类型计数。rekey.csv 允许字段替换。extra_cells.csv 同时按面板、条件、训练臂和请求单元分组。probes.csv 排除参考动作行，bounds.csv 每项共享界只计一次。原始 v5 表格留档。
