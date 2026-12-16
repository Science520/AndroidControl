# 历史会不会同时示范输出格式？

**投稿判断**　“动作历史影响 GUI 预测”“模型会模仿提示中的格式”“改名可以减少复制”都有先例。检索到的原文中，未发现同时满足下列四点的等价对照。这个范围内可以继续研究。不能据此声明首次发现或排除尚未收录的工作。

1. 使用同一条真实中断轨迹、同一目标、同一当前截图和相同历史动作值。
2. 只替换先前 JSON 中标识动作类型的结构键，保持当前所需的 `action` 键、输出参数与评分规则不变。
3. 同时测试完整记录和只给动作类型的记录，测量改名对无效率的差中差，并在相同轨迹上使用两个事先指定的别名。
4. 分开核算输出无效、必需参数遗漏、错误但合法与严格正确，验证减少漏参能否转化为正确动作。

## 项目内的直接对照

|已有证据|重叠|仍然开放的问题|
|---|---|---|
|[11 月格式对照](../stage3/format_shift_results.md)|命名与排序在相同内容下会改变表现。目标加历史模型的外层标题改名损失 2.1 点，重排损失 3.1 点。|改的是标题及字段位置，历史记录内部键完整。未交叉动作参数可见性与历史键。|
|[12 月早期调研](../history_resume_20261215/RELATED.md) 和 [原实验](../history_dsw34193_20261215/REPORT.md)|历史缺失和当前状态提示影响预测，已查阅历史表达、压缩和恢复。|没有历史记录时也能声明任务已开始。本次的关键对照都保留记录。|
|[A 队列](../history_transfer_20261216/COHORT_A.md)|在 T 下观察到 657 个仅给动作名却遗漏必需参数的输出。H 相比 T 净增 419 次匹配，其中 367 次来自只有 T 无效的配对。|这是生成后记账，条件变化同时影响信息和文字形式。C 使用新的 1,000 条轨迹前瞻验证固定假设。|
|[授权与来源调研](../reassessment_20261215/LITERATURE.md)|历史记录含有可能被复用的参数。|该方向关心谁授权使用参数。当前方向关心是否生成完整且正确的动作。|

## 外部工作和审稿风险

|原文|已有贡献|对本研究的限制|
|---|---|---|
|[ScaleTrack，`3.3.2 和表 5](https://arxiv.org/pdf/2505.00416#page=9)|在 AndroidControl 上交叉训练和测试时的历史表达，比较低层指令与动作序列。|不能把历史表示敏感性当新发现。本研究在每个完整度层内保持历史内容和顺序相同。|
|[Harness Tax for GUI Agents，`5](https://arxiv.org/pdf/2611.36377)|系统改变动作接口、输出协议与历史表示，区分格式失败和执行错误。|最贴近的 GUI 系统研究之一。需明确这里只有历史键名变化，接口及当前答案契约不动，终点是离线提议。|
|[History-Aware Reasoning for GUI Agents](https://arxiv.org/abs/2511.09127) 和 [HiconAgent](https://arxiv.org/abs/2512.01763)|分别研究显式历史推理和历史上下文优化。|不能宣称首次利用历史、首次提出历史压缩或带来新的训练方法。|
|[Rethinking the Role of Demonstrations](https://aclanthology.org/2022.emnlp-main.759/)|上下文示例会提供格式、标签空间及输入分布信息。|隐式示范是有根据的解释假设。观察到行为差异不能证明内部机制。|
|[Z-ICL，`4.2](https://aclanthology.org/2023.acl-long.129.pdf#page=4)|以同义标签替换伪示例中的原标签来降低直接复制。|从干预思想上最接近。这里改变真实历史中的键，动作值不变，观察的是结构性漏参、有效性和匹配。改名本身不足以构成新算法。|
|[PA-Tool](https://aclanthology.org/2026.acl-long.948/)|按模型熟悉度选择工具组件的名称，减轻 schema 不匹配。|词汇熟悉度是竞争解释。我们固定当前工具契约与两个别名，不按生成结果筛选词。|
|[Mechanisms of Prompt-Induced Hallucination](https://aclanthology.org/2026.acl-long.1941.pdf)|在视觉语言任务上讨论提示复制及格式一致性，并做内部干预。|没有注意力或表征层干预时只能报告行为结果。|
|[Output Format Bias](https://aclanthology.org/2025.naacl-long.15/) 和 [结构化输出的因果分析](https://aclanthology.org/2026.findings-eacl.91/)|分别讨论格式合规与任务性能的区分，以及格式约束研究中的混杂。|不能仅在双方输出均合法的子样本上估计主效果。合法错误不能计为获救。|

## 可证伪的解释

令 \(I\) 为严格无效率，\(k\) 为历史键。首先估计

\[
\Delta_k=[I(T,action)-I(T,k)]-[I(H,action)-I(H,k)] .
\]

这里的 I 以百分点表示。若更名只带来一般性的词汇扰动，H、T 两组可能同向变化。正的交互只能排除完全相同的加性效应。若一个别名降低无效率却增加错误坐标、错误启动或等待，论文应同时给出这些代价。两个别名等长有助于排除长度，无法排除同一分词器下的词频、语义、微调记忆或键位置与参数完整度的交互。

**下一项判别实验**　独立操纵输入历史键和所要求的输出键，平衡两个键的训练频率和输出协议，预先固定评测映射。若起作用的是同名关系，则切换输出键时，漏参高发的位置应随匹配关系移动。若始终由某个固定词主导，则更支持词汇或训练分布解释。本次没有追加这个实验。

## 范围与适合的写法

2026-12-16 UTC 检查项目早期调研、ACL Anthology、arXiv 和公开检索结果。查询覆盖 GUI action history representation、history format ablations、tool schema renaming、copying demonstrations、prompt-induced formatting 与 output format bias。逐项核对关键论文的干预对象及评价终点。该检索不是全库系统综述，未检索到等价实验不构成全球优先权证明。

> Prior work has established sensitivity to history representations, demonstration formats, and tool naming. We test whether structural overlap between past records and a fixed next-action schema interacts with argument omission in GUI histories. We track both validity and paired transitions to correct predictions, allowing a format change to improve compliance while leaving action selection unresolved.
