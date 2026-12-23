# AndroidControl 成组指令标注工具

> **需要恢复历史实验？** 请从 [实验恢复指南](reproduction/README.md) 开始。这里提供论文复核、私有数据恢复、适配器索引与免训练推理步骤。

本地单人标注：一张原图、两个不同点击意图、每意图两种同义说法，固定为 A1/A2/B1/B2。
界面使用 **Label Studio Community Edition 1.23.2**，Python SDK **2.1.2**，Python **3.12.12**。
完整依赖在 `uv.lock`；当前 macOS arm64 环境的实际包清单另存于 `requirements-macos-arm64-py312.lock`。
不调用模型、不训练、不运行模拟器、不下载权重、不自动批准真实数据。

## 这台机器现在可直接开始

服务已在 **http://127.0.0.1:8080** 启动，首批 20 个 pilot 候选在：

**http://127.0.0.1:8080/projects/1/data**

用户名为 `annotator@localhost.local`。随机密码和 API key 保存在本地忽略文件
`state/credentials.json`（权限 600）；用编辑器查看其中的 `password` 登录，勿将该文件提交或分享。
`ac-annotate login-info` 只显示位置，不打印密钥。

已真实读取官方 `android_control/android_control-00015-of-00020` 的前 40 条完整 episode：
261 张原图、221 个源动作、88 个 train 点击候选，前 20 个分入 pilot。
2026-11-11 的审计已确认首批 20 条标注落盘，部分仍有草稿或待修订问题；见
[pilot 审计摘要](docs/pilot20_audit_summary.md)。该记录不是当前状态或 approved 结果，实际状态以本地服务为准。
当前 pilot 进入[人工草稿确认与 self_review 流程](docs/pilot_human_review.md)：
[Project 5 草稿对比](http://127.0.0.1:8080/projects/5/data/)先处理原任务 4、5、9、13，
保留 Project 1 的所有版本和草稿。四项人工提交后才创建新 checkpoint 与独立的 20 条复核项目；
当前不启动主队列、导出或训练。
这不是完整分片下载：读取 125,173,770 字节（119.38 MiB）压缩前缀，原对象 2,345,501,105 字节。
完整对象的 MD5/CRC32C **未验证**；每条保留记录的 TFRecord CRC 与本地文件 SHA256 已验证。
本次来源、原图、原始 record、树及元数据共约 626 MiB；环境及安装缓存另约 1.6 GiB。

## 最短使用流程

在项目目录执行；本机已安装，无需再下载：

```sh
source .venv/bin/activate
ac-annotate start --detach
ac-annotate doctor
ac-annotate import --queue protocol_pilot
```

打开上面的 pilot 地址，从 Data Manager 选任务开始标注。字段说明见
[中文标注规范](docs/annotation_guide.md)。画 A/B 各一个框和点，写四句，选择语言和来源，
逐项核对语义；完成时把初标状态选为 `submitted`，点击 Label Studio 的 **Submit / Update**。
坏样本可只填 `rejected` / `needs_context` / `needs_review` 与理由后提交。

**中途保存的可靠操作**：初标状态选 `draft`，点击 **Submit / Update**，随后做 checkpoint。
不要把“文字还在输入框里”视为保存成功。Label Studio 的原生草稿 API 已验证落库并可重启恢复，
但本次浏览器连接组件故障，**尚未实测前端自动草稿保存的触发时机、四框编辑与画布拖动**。
开始时先在测试项目确认一次保存/重新打开，或使用上述显式保存方式。

完成一批 submitted 后：

```sh
ac-annotate checkpoint
# 将上一条输出的 path 填入下面命令；不要填 exports 的路径。
ac-annotate make-review-tasks --checkpoint checkpoints/checkpoint-实际时间与后缀
```

打开命令输出的普通“复核”项目。它只预填该 checkpoint 的人工内容，决策默认留空。
检查、必要时修正，明确选择 `review_decision=approved` 和 `review_type=self_review`，再提交。
未通过的选择 `needs_review` / `needs_context` / `rejected`。同一人不能标成独立复核。

```sh
# 省略 --checkpoint 会读取服务当前状态，制作新快照后校验/导出。
ac-annotate validate
ac-annotate export-approved
ac-annotate backup
```

输出目录不可覆盖，数量可以合法为 0。只有与复核来源内容版本匹配、人工通过且结构校验合格的组
才导出，每组恰好展开 4 条。编辑原初标后，旧通过记录不能批准新内容；应重新 checkpoint、建复核。
`--checkpoint <固定路径>` 是明确导出该快照时刻，不会读取之后的页面修改。

pilot 用于修订规范。规范稳定后继续主队列（当前另有 68 个候选，不承诺全部可用）：

```sh
ac-annotate import --queue main_annotation
# 后续若准备独立测试用途的清单，排除 pilot：
ac-annotate export-approved --exclude-pilot
```

## 新机器安装

```sh
sh scripts/setup.sh
source .venv/bin/activate
ac-annotate start --detach
```

安装脚本使用当前 Python 引导 uv，再在项目内准备 Python 3.12.12 和锁定依赖。
有 uv 时也可 `uv sync --frozen --extra dev`，然后复制 `config.example.yaml` 为 `config.yaml`。
不需要 Docker。退出前台服务用 Ctrl-C；后台服务用 `ac-annotate stop`。
服务、数据库、密钥、源数据和标注均持久保存；重启不会生成临时数据目录。

## 真实数据下载与本地输入

先发现对象，不下载数据集：

```sh
ac-annotate discover
```

2026-11-08 实测：20 个分片合计 49,930,232,975 字节；两个真实 split JSON，以及一个不当作分片的
`android_control/` 对象。不要根据本说明编号猜测后来对象，始终以 discover 的精确清单为准。

推荐小规模启动：顺序读取完整记录，下载预算含 split 元数据，达到预算则保留已完整读取的记录及诊断：

```sh
ac-annotate fetch --object android_control/android_control-00015-of-00020 --stream-episodes 40 --budget-mib 256
# 使用 fetch 输出的 sample.tfrecord 路径：
ac-annotate inspect-source --local-shard data/raw/streams/prefix-实际目录/sample.tfrecord --max-episodes 3
ac-annotate prepare --local-shard data/raw/streams/prefix-实际目录/sample.tfrecord --max-episodes 40
ac-annotate import --queue protocol_pilot
```

`max_episodes` 限制解析量，不限制分片大小。前缀模式从 gzip 开头顺序读，不用 Range 随机定位 episode，
不声称完整 gzip/对象校验通过，不能随机访问原压缩分片。流式中断后换新前缀目录重新顺序读取，
已完整记录保持不变；完整对象模式才支持按原压缩字节断点续传，并校验 generation、size、MD5、CRC32C。

需要完整分片时明确提高预算；以下约 2.18 GiB，**目前未运行此完整下载**：

```sh
ac-annotate fetch --object android_control/android_control-00015-of-00020 --budget-mib 2300
ac-annotate prepare --local-shard data/raw/objects/android_control-00015-of-00020 --max-episodes 40
```

已有普通/GZIP TFRecord 可放在 `data/raw/local/`，扩展名不限制（按 gzip magic 识别）：

```sh
ac-annotate fetch --local-shard /absolute/path/to/existing.tfrecord.gz
ac-annotate inspect-source --local-shard /absolute/path/to/existing.tfrecord.gz --max-episodes 3
ac-annotate prepare --local-shard /absolute/path/to/existing.tfrecord.gz --max-episodes 40
```

外部路径输入会另存一份不可覆盖的本地源副本，需预留原分片大小的空间。把真实 `splits.json` 和
`test_subsplits.json` 放在 `data/raw/objects/`（正常 fetch 会带上）；缺失时保留 unknown，不生成 train 候选。
先取得 split 再首次 prepare；已有不可变来源的 split 若需修订，应另建数据根重新导入，不能覆盖旧来源。
不要把手工仿造的 split 或演示素材放进研究数据根。

## 校验、素材与版本

所有 PNG 保持原始 bytes，不裁剪、不烧录标注。local-files 服务限制到 `data/media`；工具通过公开 SDK
注册图片子目录的本地存储权限，但不调用 storage sync，防止按图片重复建任务。任务使用
`/data/local-files/?d=images/...png`，没有 `file://`。

`prepare` / `import` 可重复执行；内容相同不变，既有 task.data 不同则报错，绝不覆盖标注。
源 manifest、原 record、split、PNG、树原文和解析 JSON 均带 hash；doctor/prepare/checkpoint/export 会核查。
JSON 仅序列化键顺序不同则保留原字节。官方 test 及重叠子集保留完整 membership，不进入候选。
精确 train/test 图像冲突隔离；只覆盖已导入部分，不能宣称全量无泄漏。最终帧和非 click 仍留在
`data/canonical/observations/`，`split_grouping_manifest.jsonl` 记录暂未纳入/unknown/final 等原因。
可用 `ac-annotate browse-source --episode-id 35` 在独立的 Image/Text 来源项目中浏览它们；
省略 episode-id 会加入所有已导入观测。非 click 明确显示“暂未纳入”，最后帧显示无后续动作，
该项目无标注控件、不参加研究导出。
family 未可靠取得时为空。候选按 seed、节点提名、app 轮转和每 episode 限量选择，不看模型表现。

格式见 [schema 说明](docs/schema.md) 和 [JSON Schema](docs/group.schema.json)。
同一 PNG 的四变体 input 只包含原图路径与当前指令；goal、源动作、树、答案框不进入 input。
主表单首版要求每意图一个非重叠框及一个点；多画、缺失、旋转、尺寸不符、越界均明确拒绝，不 clamp。
程序不能证明同义性、动作身份或可执行性；勾选记录的是人的判断。

## 备份与恢复

先保存表单，再运行 `ac-annotate backup`。它复制素材、manifest、映射、快照和导出，并使用
**SQLite online backup API** 生成一致性数据库副本及 integrity_check，包含 WAL 已提交状态；
不是直接复制活动 SQLite 文件。不承诺尚未送到服务器的输入或每次按键历史。
备份目录含账号/数据库，权限 700，应保存在可靠磁盘并限制访问。

```sh
ac-annotate restore --backup backups/backup-实际目录 --destination /path/to/empty-restored-runtime
# 若原服务仍在运行，先在恢复配置中改为另一个 loopback 端口，例如 8081。
ac-annotate --config /path/to/empty-restored-runtime/config.yaml start --detach
ac-annotate --config /path/to/empty-restored-runtime/config.yaml bootstrap-project --queue protocol_pilot
ac-annotate --config /path/to/empty-restored-runtime/config.yaml doctor
```

恢复目标必须为空，不会覆盖现有数据；bootstrap 会为恢复后的素材绝对路径登记访问权限。
恢复时使用同一版代码与 lock。数据库和素材路径恢复已实际测试，20 个真实候选及原图 hash 均一致。
若仅剩 checkpoint，可查看 `ls_initial.json` / `ls_reviews.json` 中完整原生任务、标注、当前用户草稿及映射；
它是审计和重建材料，完整的一键恢复使用 backup。快照关联靠 checkpoint/content hash，绝对路径仅供诊断。

## 验证和交付

```sh
pytest -q
```

关键测试及真实检查记录见 [验收记录](docs/verification.md)。独立 synthetic API 端到端测试脚本
`scripts/verify_local_e2e.py` 会使用 8082 和 `test-runtime/`，不属于研究标注。
浏览器组件故障尚阻止人工点击式 UI 验收；不把它写作已通过。
完整分片续传网络测试、全量重复检查、pHash 近重复、后续实验与内部划分算法均未开展。

用户标完后保留**整个正式 exports 子目录**，至少包括：

- `annotation_groups.jsonl`、`examples.jsonl`
- `source_manifest.json`、`export_manifest.json`
- `qa_report.json`、`qa_report.md`、`review_queue.csv`、`dataset_card.md`
- `split_grouping_manifest.jsonl`、`native_checkpoint/`
- 与示例相对路径一致的 `media/images/*.png`

另离线保留 `data/`、`state/`、`checkpoints/` 和一致性备份；这些运行文件均不提交 git。
本工具仅准备人工数据，不证明研究假设，也不把四条指令视作四个独立状态。

官方格式、版本、许可与参考链接见 [upstream_references](docs/upstream_references.md)。

## 已上传的原始标注与备份

经用户授权，首批 20 个任务的原始服务器标注、3 份独立草稿、对应原图和冻结快照已归档至
[pilot20 原始资料](artifacts/pilot20/20261112T075905Z/README.md)。这不是 approved 导出。
完整可恢复备份以 AES256 加密附件保存在该目录所链接的 GitHub Release；解密口令单独留在原机器，未上传。
日常运行的 data/state/backups 等目录继续由 .gitignore 排除，只有明确选择的归档副本进入仓库。
