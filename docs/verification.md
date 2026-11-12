# 2026-11-08 验收记录

环境：macOS arm64，Python 3.12.12，Label Studio CE 1.23.2，SDK 2.1.2，protobuf 6.33.5，Pillow 12.3.0。
`uv sync --frozen --extra dev` 已实际执行，163 个包与完整 lock 一致。

## 真实来源检查

官方 GCS discover 实际返回 23 个对象：20 个分片、两个 split JSON、一个同名目录对象。
20 分片总量 49,930,232,975 字节，不下载全量。
从清单中最小的 `android_control/android_control-00015-of-00020`（generation 1717542237746755，
2,345,501,105 字节）顺序读取前 40 条完整记录。实际读取 125,173,770 字节压缩前缀，保存在
`data/raw/streams/prefix-20261108T071404.335131Z-764abd/`。

不完整 gzip 前缀原字节与转换成普通 TFRecord 的完整记录子集分开保存，后者每条记录校验 TFRecord CRC。
不是完整分片下载；未验证整对象 MD5/CRC32C 或 gzip 文件尾。split 完整对象已核对大小及可用 MD5/CRC。

真实 schema 已在 `data/canonical/inspect_source.json` 记录：

| feature | 实测类型 |
|---|---|
| episode_id | int64_list，长度 1 |
| goal | bytes_list，长度 1，UTF-8 |
| screenshots | bytes_list，PNG |
| accessibility_trees | bytes_list，官方 Forest protobuf |
| screenshot_widths / screenshot_heights | int64_list |
| actions | bytes_list，UTF-8 JSON action_type 字典 |
| step_instructions | bytes_list，UTF-8 |

前 3 条 episode ID 15/35/55，截图数 7/11/10，动作和指令数分别 6/10/9，PNG 1080×2400。
40 条均通过整 episode 对齐和尺寸校验，无 quarantine；共 261 观测、221 动作，40 张最后帧无动作。
动作统计：click 150、input_text 17、scroll 22、open_app 16、wait 10、navigate_back 5、long_press 1。
该样本未出现 navigate_home，但规范化分支已实现；不补造 wait 时长、不合并动作。
261 份树都由官方 protobuf 成功解析，原始 bytes、parser commit、节点属性和局部引用保留。

人工查看了 episode 15 的 observation 0/1 原图：step 0 的菜单按钮指令与 (74,220) 对应左上菜单，
下一原图确实显示菜单；step 1 的 +New 指令与 (71,371) 对应菜单项。
这只核对源对齐，不是给其人工增补 A/B、也不是批准任何真实组。

抽取后 train 点击候选 88 个，pilot 20、main 68；unknown 0、已导入范围内精确 train/test 冲突图 0。
不代表全数据集无冲突。当前真实研究项目 1 的 20 个任务无标注、无 approved。

## 自动化关键检查

`pytest -q`：11 个测试通过（含纵/横方向的参数化测试），覆盖：

- 完整 Example/PNG/protobuf 导入，N/N−1 对齐、最后帧、重复 instruction 保留、未知 action 字段。
- prepare 幂等、源图误改报错、异常长度 quarantine、TFRecord CRC 损坏拒绝。
- 400×800 与 1600×900 百分比→像素转换；100% 点越界不 clamp、点框与源尺寸绑定。
- A/B 框点各恰一个，多画/缺字段明确报错，四槽位顺序与 input 白名单。
- 最新取消不回退旧 annotation，保存草稿阻止导出，预填不视为人工提交，内容变化产生新 hash/revision。
- 精确 train/test 重图隔离，重叠 test membership 保留。
- wait/input_text 保持源语义，不补时长或隐含 click/Enter。
- 从前缀来源追加整对象校验不改已有组，新的证据单独入总 manifest；显式 synthetic_demo 来源不生成研究候选。

prepare 跨独立 Python 进程重跑真实 40 条记录成功，修复了 protobuf map 序列化键顺序不同的幂等风险。
重复 import 返回 created=0 / total=20；重复 checkpoint 总是生成独立目录。
无真实标注时正式 export 返回 approved_groups=0、examples=0，review_queue=88，文件齐全。

## 实际 API 端到端与恢复

使用独立测试运行目录 `test-runtime/synthetic_e2e_verified/` 和独立服务 8082，
所有图片和指令均为 **synthetic_demo 测试素材**；写入的 approved 只用于验证程序，不是研究数据。

已实际完成：

1. 用公开 SDK 创建完整表单、保存合成标注，用公开 REST 保存内容不同的原生草稿。
2. checkpoint 同时含该标注与草稿；停止并重启服务，再 GET 确认二者仍存在且内容一致。
3. 官方 local-files 路由返回测试 PNG；真实研究项目也已单独读取 PNG 并核对 SHA256。
4. 从固定 checkpoint 创建普通复核项目，预填只存在 predictions 中，annotations 为空，没有自动批准。
5. 重跑 make-review-tasks 不重复建任务。
6. 合成复核提交 self_review 后，导出恰 1 组 / 4 条，input 只有白名单，原图相对路径可读。
7. 改原 annotation 的 A1 后制作新快照，旧审核被 review_source_revision_mismatch 排除，导出回到 0。

测试报告位于上述目录的 verification.json。早期同一 8080 服务中还有两个名字含 TEST ONLY /
synthetic_demo 的项目；它们不在真实 projects.json 的映射中，不参与真实快照/导出。
所有测试运行材料和项目状态另存 test-runtime，已被 gitignore 排除。

对真实运行数据已生成 SQLite online backup API 一致性副本，PRAGMA integrity_check=ok；
恢复到 `test-runtime/restored_backup/`，在 8081 独立启动，检查了 20 个任务、来源 artifact hash，
重新登记恢复路径权限后 local-files 返回同一 PNG hash。恢复测试服务已停止，真实 8080 服务保留。
另用 episode 35 的 11 张源观测验证独立来源浏览项目，包含 open_app/wait/scroll/input_text 和最后帧；
无标注控件，重复加入不建新任务，该项目不进入研究导出。

## 明确未完成的验证与限制

- **前端点击式/视觉 UI 验收未完成**：Browser 连接报告缺失旧版本路径
  `/Users/audrey/.codex/plugins/cache/openai-bundled/browser/26.1016.61520/scripts/browser-service.mjs`；
  当前技能包为 26.1021.31345。备用 Computer Use 连接超时并重置，未控制到页面。
  已验证服务端接受 initial/review XML、task data、目标几何、独立文本结果和素材路由；
  这些不能冒充四文本框实际编辑、框点拖动、非正方形显示及前端自动草稿保存已通过。
  开始研究标注前，应在 TEST ONLY 项目或独立测试服务手工检查一次。
- 原生草稿后端落库/重启已验证；**前端自动触发草稿保存的时机未验证**。可靠保存路径为
  draft + Submit/Update，再 checkpoint；不要仅关闭未提交输入框。
- 完整 2.18 GiB 分片下载与真实网络断点续传尚未跑；仅 split 元数据整对象 checksum 和
  分片前缀/完整记录 CRC 已实测。完整下载模式实现 size/MD5/CRC32C、generation 和 Range 字节续传检查。
- 数据有限、筛选偏向少量 episode、全量重复/跨来源冲突未知。近重复/pHash、内部划分、模型测试和训练未做。
- 只有一个标注者的 self_review，不宣称多人一致性；程序不证明同义性、意图互斥和按钮执行成功。
- SQLite/素材全量备份便于恢复但会占用额外磁盘，约随来源数据增长；无企业级审计或每按键历史。
