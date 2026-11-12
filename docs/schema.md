# 研究格式 1.0.0

这是本项目人工增补格式，原始 AndroidControl 是 GZIP TFRecord / tf.train.Example。
原生 LS JSON 保存在 checkpoint，研究格式保留显式百分比到原图像素的转换结果。
正式约束见 [group.schema.json](group.schema.json)；模型定义在 `models.py`，跨字段检查在 `annotations.py`。
`Group.model_json_schema()` 可重新生成 schema。扩展字段或多答案 UI 需提升 schema_version。

## 层级及固定类型

| 层级 | 主要字段与含义 |
|---|---|
| group | schema_version 字符串 1.0.0，group_id 稳定字符串，revision 正整数 |
| source | dataset=AndroidControl，episode_id 字符串，step/record_index 非负整数，源 URI、checksum 对象、memberships 字符串数组、split 文件结构/sha、image_relpath、sha256、PNG 整数宽高、app 与推导来源、source_manifest_id、importer_version |
| observation_spec | scope=screen_local_next_action；model_visible 恰为 raw_screenshot/variant_instruction；history_policy=none |
| source_reference | 原 goal、step_instruction、action JSON；树原始/解析路径及版本；episode observation 上下文定位，仅作参考 |
| action_sets | 对象 A/B，各为 accepted-action 数组；首版每个恰一个 click，target_id，4 个浮点边界，2 个浮点点击坐标，可空 node_ref、可见证据、目标来源、verification_level |
| variants | 按 A1/A2/B1/B2 顺序的 4 个唯一槽位；intent_id/action_set_id 为 A/B；instruction、language、text_origin、可空 source_text_reference、相同 image_sha256 |
| semantics | contrast_type、decisive_difference、五个布尔人工判断 |
| lineage | 可空 source_family_id，family_provenance，duplicate_cluster_id，protocol_pilot 布尔值，seed 整数、规则版本 |
| review | approved，标注/复核用户 ID，self_review/independently_reviewed，来源和最终内容 hash、confidence、reason_codes 数组、notes、ISO 时间、原/复核 annotation ID、source_revision、checkpoint_id、review_project_id |

action_sets 用数组表达可接受动作集合，但 v1 UI/核心校验固定每个意图一个目标。
多个不同但合理的目标进入 ambiguous/needs_review，不能静默取第一个。
目标 `node_ref` 首版可空；导入节点引用同时含 episode/observation/window/node 索引以及原 window/node ID，
不能把 node ID 当作跨截图稳定身份。完整属性在 source_reference 指向的解析文件中。
source_family_id 无可靠证据则 null / unavailable，不由 goal 文本相似度猜测。

## 坐标

LS 的矩形和关键点为 **0–100 百分比**，不是像素也不是 0–1：

```text
x_pixels = x_percent / 100 * source_width
y_pixels = y_percent / 100 * source_height
bbox = [x/100*W, y/100*H, (x+w)/100*W, (y+h)/100*H]
```

原图 W/H 来自 PNG，并与源宽高以及 LS original_width/height 三方一致。
框采用连续边界 0 <= x1 < x2 <= W / 0 <= y1 < y2 <= H；点 0 <= x < W / 0 <= y < H，
位于对应框 [x1,x2)×[y1,y2)。保持浮点，不量化，不参考浏览器显示尺寸。
首版要求非旋转、A/B 区域无正面积交集；边界非法立即报错，不 clamp。
点、框通过 A/B 标签关联，不使用相同 region ID 的假设。
几何不重叠仍不证明是不同语义控件，动作身份要人工确认。

## 来源与不可变绑定

group_id = `ac-` + 对 dataset 来源 URI、record_index、episode_id、observation 索引的稳定 hash 截断值。
修改文字不会改变 ID；不同来源的同图仍保留不同 group，并由 sha256 duplicate_cluster_id 关联。
每 episode 有不可覆盖的独立 manifest；source_manifest_id 引用它的内容 hash。
总 source_manifest 汇总 episode、对象版本和所有本地来源产物 hash；自身带 manifest_id。
后续追加 episode 会产生新的总 manifest，并保留旧版本。不能覆盖已有 episode 的来源事实。

模型 raw screenshot 的字节不变。原始未知 feature/动作字段保留在完整 Example/action JSON 中。
schema/对齐/尺寸异常进入 quarantine，不截断、不补造源动作。
原对象若只读取前缀，source_checksum.full_object_verified=false；record SHA、前缀 SHA、对象 generation、
上游 MD5/CRC32C（未验证）和实际读取字节数分开记录。没有上游 checksum 的本地文件只声明本地 SHA。

## 版本和复核选择

实际语义标注内容（文本、来源、证据、几何、语义判断、理由、置信度、备注）和 source_binding_hash
共同生成内容 hash；忽略 LS region ID、数组顺序及初标/复核状态控件。
每个新内容 hash 获得新正整数 revision。重复 checkpoint 内容不变则 revision 不变；精确恢复到
已有内容 hash 时引用原 revision。原生 annotation ID、更新时间和 checkpoint 仍分别留存。

同任务多个 annotation：按服务器 updated_at、ID 取最新；最新若取消/跳过，不回退旧版本。
存在任何当前用户保存草稿时该 task 暂不导出。纯预填（predictions 或 last_action=imported）不是提交。
初标必须 submitted。复核必须对应固定 checkpoint 的原 annotation ID 及来源内容 hash；
选该组最新创建的复核项目，未完成/未批准即排除。复核修正形成新明确 revision，保留 source_revision/hash。
单人复核记录为 self_review，不报告多人一致率。

默认 export-approved 先制作当前服务快照。显式 --checkpoint 导出该固定快照的状态，
而不是读取之后的服务编辑；同时仍检查当前来源完整性和已知的精确 train/test 冲突。
审核记录不依赖页面筛选。hash 及快照用于发现误改/绑定版本，不是抵御有意重写全部文件的签名系统。

## examples 与输入白名单

每个组恰好展开四条，保留 group_id/revision/variant_id。
`input` 只有 `raw_screenshot`（相对导出根目录路径）和 `variant_instruction`。
`target.accepted_actions` 单独存框/点；`metadata` 存 hash、语言、pilot。
原 goal、源动作、树答案节点、A/B 标签、解释不能进入 input。不要将冲突的原 goal 与 B 指令一起输入。
正式导出复制 approved 所需原图，保持 `media/images/...png` 相对路径。
完整原始来源仍需保留 data/ 或 backup；导出不重复打包所有未批准状态的素材。

英文是默认核心导出；中文用 --language zh 生成另一个不可覆盖目录，不混在同一次导出。
四句不能拆成四个独立状态，未来内部划分需按 episode、图片重复关系的**传递闭包**分组，
再保持四变体同分区。pilot 要排除独立最终测试。

`validate --groups <file>` 检查 schema、跨字段关系、来源绑定、图像 hash；
它不单凭一个导出的 review 字段证明审核真实性，正式 export 的审核门槛由 native checkpoint 的关联校验承担。
