# 历史记录的字段名和下一步输出

**DONE**　9B interface gate failed. B and C9 skipped.

[冻结方案](PLAN.md) · [相关工作](RELATED.md) · [执行命令](COMMANDS.md) · [逐卡审计](GPU_AUDIT.md)

共请求 21741 次，存储 21741 次生成，含开发集批量核对。未启动阶段为 V, B3, B9, C9。

## C3

等长敏感性分析含 1000 条。完整结果见 [配对表](effects.csv) 与 [动作诊断](arms.csv)。

|比较|百分点和 95% 区间|正 / 负配对|
|---|---:|---:|
|I_H-H_event|+0.00 [0.00, 0.00]|0 / 0|
|I_H-H_kind|+0.00 [0.00, 0.00]|0 / 0|
|I_T-T_event|+6.97 [5.77, 8.23]|257 / 48|
|I_T-T_kind|+19.77 [17.97, 21.63]|597 / 4|
|I_event|+6.97 [5.77, 8.23]|257 / 48|
|I_kind|+19.77 [17.97, 21.63]|597 / 4|
|Y_H-D|+7.47 [5.27, 9.70]|410 / 186|
|Y_H-T|+14.20 [12.23, 16.23]|516 / 90|
|Y_H_event-H|+0.17 [-0.53, 0.87]|50 / 45|
|Y_H_kind-H|+0.63 [-0.20, 1.47]|72 / 53|
|Y_T-D|-6.73 [-8.80, -4.67]|187 / 389|
|Y_T_event-D|-3.07 [-5.03, -1.07]|214 / 306|
|Y_T_event-T|+3.67 [2.67, 4.70]|168 / 58|
|Y_T_kind-D|+4.07 [2.33, 5.80]|243 / 121|
|Y_T_kind-T|+10.80 [9.33, 12.33]|360 / 36|
|action_only_event|+6.87 [5.70, 8.13]|254 / 48|
|action_only_kind|+19.67 [17.87, 21.53]|594 / 4|
|omission_event|+6.87 [5.70, 8.13]|254 / 48|
|omission_kind|+19.67 [17.87, 21.53]|594 / 4|

|历史|正确 / 总数|无效|缺参数|输出别名|合法同类型|指针错误|
|---|---:|---:|---:|---:|---:|---:|
|D|1575 / 3000|0|0|0|2289|871|
|H|1799 / 3000|0|0|0|2387|658|
|H_event|1804 / 3000|0|0|0|2399|654|
|H_kind|1818 / 3000|0|0|0|2413|658|
|T|1373 / 3000|684|681|0|1875|487|
|T_event|1483 / 3000|475|475|0|2035|514|
|T_kind|1697 / 3000|91|91|0|2350|676|

通过条件 {'event_interaction': True, 'full_noninferiority': True, 'kind_positive': True, 'type_gain': True}

按预设标准推荐 event。交互项正值表示仅类型历史的无效率下降更多。只有错误变为严格正确才计入胜。

[论文图](paired.pdf) · [配对错误流向](transitions.csv)

## ACL paragraph

On 1,000 held-out AndroidControl interruptions, we varied the key in past action records while fixing the next-action schema. Across three fixed 3B adapters, replacing action with event reduced invalidity by 6.97 percentage points more for type-only than for full histories (95% paired episode bootstrap CI 5.77 to 8.23). Offline agreement changed by +3.67 and +0.17 points, respectively. Lexical sensitivity remains an alternative explanation.

## 9B 共同接口

|阶段|U2 合法|flag 合法|U2 点击|S2 启动|批量一致|峰值 MiB|通过|
|---|---:|---:|---:|---:|---:|---:|---|
|dev1|25/120|24/120|0/79|12/19|5|20888.0|False|
|dev2|32/120|27/120|4/79|12/19|6|20892.0|False|
|dev3|39/120|31/120|7/79|11/19|5|21324.0|False|

没有解封 B 的比较，跨模型迁移仍待验证。

无效始终计错。所有对比在轨迹内先平均固定适配器，再用同一队列的 10,000 次配对重抽样给出双侧百分位区间。原始记录有两次先前点击横坐标略大于 1，保留原值。按字段名干预仍改变词汇和熟悉度，无法直接识别内部复制过程。离线示范一致性不能推断真实任务成功。

下一步可在训练中平衡字段使用频率，并独立交叉更改历史键和目标键。若同名关系起作用，切换输出规范时，漏参差异应随同名关系转移。
