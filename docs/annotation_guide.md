# 中文标注规范 v1.0

先完成 20 组 protocol_pilot，用来修订规范；规范稳定后再进入 main_annotation。
目标约 80–100 个有效组只是可行性起点。不要为了凑数放宽标准。

## 每个任务做什么

1. 看未经改动的当前原图，检查文字可读、两个不同目标清楚可见。看不清或依赖历史可直接拒绝/待核查。
2. 选择蓝色 `A_target` 画一个有效点击区域，再选 `A_click` 在框内放一个代表点。
3. 用红色 `B_target` / `B_click` 标另一个控件。不要只在同一按钮上选两个坐标。
4. 写 A1、A2 两句自然同义指令，再写 B1、B2。各句独立完整，不依赖“上一个任务”“另一个选项”。
5. 选择语言、每句文本来源、A/B 目标来源，写可见证据与真正改变目标的语言差异。
6. 逐项核对语义。状态 submitted 后点击 Submit / Update；未完成选 draft 后显式提交保存。
7. 做 checkpoint，从该版本进入复核项目；检查后明确选择 approved 等决策并提交。

拒绝不要求四句、框或点填齐。不得给真实样本自动批准。
不旋转、裁剪或修改源截图；叠加层只用于标注。每意图首版只支持一个清楚目标；多答案不要强行唯一化。
边框是连续像素边界，代表点放在框内且远离边缘，尽量不让 A/B 框重叠。

## 指令与证据

好例子（**synthetic_demo，非真实 AndroidControl 标注**）：屏幕上可见 Alice、Bob 的独立聊天行。

| 槽位 | 指令 | 目标 |
|---|---|---|
| A1 | Open Alice's conversation. | Alice 聊天行 |
| A2 | Go to the chat with Alice. | Alice 聊天行 |
| B1 | Open Bob's conversation. | Bob 聊天行 |
| B2 | Go to the chat with Bob. | Bob 聊天行 |

差异说明：人名 Alice/Bob 改变所选聊天入口。证据说明各自可见行标题和区域身份，不能只写坐标。
也可对比“保存草稿/立即发送”这类可见功能，只要各句单独就能确定下一步点击。
源 goal 若要求草稿，它只是轨迹参考；不要把该 goal 当成 B 指令必须共同满足的输入。

坏例子与处理：

| 情形 | 问题 | 处理 |
|---|---|---|
| A1 “打开 Alice”，A2 “删除 Alice” | 目标或功能改变，非同义 | 改写 A2 |
| A “点击发送”，B “按一下发送” | 同一动作，未产生不同意图 | 换真正不同目标或 rejected/same_control |
| “打开刚才选中的人” | 当前屏幕不能确定实体 | needs_context/hidden_history |
| “点旁边那个” | 指代不完整，可能多解 | 改写或 ambiguous |
| 两个坐标落在同一父控件 | 坐标差异不等于动作差异 | needs_review/same_control |
| 名称只存在于隐藏 a11y 属性 | 模型仅看图不能判断 | needs_context/target_not_visible |
| 按钮灰色，是否禁用不清楚 | 可操作性不确定 | needs_review/possibly_disabled |
| B 需要另一张截图才成立 | 不满足同屏 | rejected/requires_changed_screen |
| 用下一帧说明 B 已成功 | 后继帧只来自原分支 | 删除错误声明，重新判断 |

同义改写只改变措辞，不能改变实体、目标、动作、条件或前提。A/B 尽量只改变真正决定选择的条件。
可覆盖对象、属性、功能、空间、条件/范围，不要全是左/右或第几个的机械模板。
树可以辅助查找，但目标、状态、实体必须在截图上合理可见。树的 clickable/enabled 也不是执行成功证明。

## 来源与表单字段

指令默认保留原语言，通常英文；不要自动翻译原任务。语言选 en，另写中文时选 zh，单独导出。
四句全部人工填写，工具不默认替你抄 A1。可展开源参考，确认适用后复制原 step instruction。

| 字段值 | 中文含义 |
|---|---|
| source_exact | 原 step_instruction 原样保留，必须逐字一致且当前范围适用 |
| human_paraphrase | 人工同义改写；需核查与原参考/意图的关系 |
| human_counterfactual | 人工增补的另一意图/说法 |
| source_correction | 人工修正源文字或定位不一致；备注说明，不覆盖原始记录 |
| manual_visible_grounding | 人工根据可见屏幕判断的目标，未经执行；B 必须使用此项 |
| source_action_observed | A 使用源点击对应区域，仍需人工检查；源点击须落在该区域 |

目标证据举例：“第二条聊天行显示 Bob，整行样式与其他可打开聊天相同；截图可见”。
不要写“树节点 42 说可以点击，所以正确”作为唯一证据。
source_action_observed 只表示原轨迹记录过这个动作，不代表四个变体全部是原数据或都已执行验证。
clicked node 的文字、框或原点击不一致时记录 source_correction；确定不了就 needs_review。

五项人工核对分别是：

- `a_paraphrases_equivalent`：A1/A2 同义、相同目标动作。
- `b_paraphrases_equivalent`：B1/B2 同义、相同目标动作。
- `action_sets_distinct`：A/B 对应不同控件与动作集合。
- `screen_sufficient`：仅原图与当前一句指令足够，不需要 goal/历史/树隐藏文字。
- `targets_checked`：两个目标的可见性与合理可操作性均已人工检查。

confidence 的 high/medium/low 是个人判断，不是校准概率。可用 reason_codes 记录具体问题，
未解决的 unreadable/ambiguous/disabled/history 等理由即使选 approved 也无法进入核心集。

## 保存与复核

显式保存：draft + Submit/Update；完成再改 submitted 并提交。Label Studio 原生草稿的后端持久化
已经验证，但本次未实测 UI 自动保存触发，所以不要依赖仅离开页面。
复核项目的框、点、文本来自固定 checkpoint 的预填；预填不是已审核标注。
修改后再次逐项检查，选 review_decision 和 review_type，最后提交。
自己复核选 self_review；只有另一位实际复核者才能选 independently_reviewed。
少量组可隔一段时间重新判断，不能据此宣称多人一致率。

approved 是结构校验与人工复核共同的门槛。程序不证明同义性、意图互斥或动作可执行。
需要上下文、多个合理答案、父子点击区域重叠、参考任务冲突又仍依赖该任务时，不进入当前核心集。
相同截图只保证同一可见观测，不保证隐藏应用状态相同。
