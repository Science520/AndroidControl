# 官方参考、实际版本与许可

访问/核查日期：2026-11-08（Asia/Shanghai）。只读取所需文件，未克隆 google-research 大仓库。

## 数据与论文

- [AndroidControl README](https://github.com/google-research/google-research/blob/master/android_control/README.md)：格式入口，不存在本项目虚构的官方 importer。采用 GZIP TFRecord、Example、PNG、N/N−1 对齐规则及 8 种源动作定义。
- [Google Research 论文页](https://research.google/pubs/on-the-effects-of-data-scale-on-ui-control-agents/) 和 [arXiv 2406.03679](https://arxiv.org/abs/2406.03679)：研究任务背景；本工具未复现其训练、合并动作或 terminate 预处理。
- [根 README](https://github.com/google-research/google-research/blob/master/README.md)：数据集 CC BY 4.0 International，源代码 Apache 2.0，二者分开。
- 精确源 `gs://gresearch/android_control/`；清单使用 [GCS JSON API](https://storage.googleapis.com/storage/v1/b/gresearch/o?prefix=android_control%2F)。实测 20 个分片及两个 split 文件，另有一个目录同名数据对象未当作 shard。
- 真实抽取对象 `android_control/android_control-00015-of-00020`，generation `1717542237746755`，size `2345501105`。分片完整下载未做，只顺序读取前缀中的 40 条完整记录，记录本地 SHA 与每条 CRC；未宣称整对象 MD5/CRC 验证。
- 实际检查的对象清单元数据没有额外 `metadata.license`；两个 split 对象也未给出另一个许可字段。遵循根说明，不将某个 README 的代码版权头当作数据许可。
- split 实测结构：splits.json 的整数列表映射 train=13603、validation=137、test=1543；test_subsplits.json 的 IDD=721、category_unseen=700、app_unseen=631、task_unseen=803，保留重叠 membership。

原数据引用：Wei Li, William Bishop, Alice Li, Chris Rawles, Folawiyo Campbell-Ajala,
Divya Tyamagundlu, Oriana Riva. *On the Effects of Data Scale on UI Control Agents*. NeurIPS 2024.
本项目的指令/目标为人工增补，不表示原作者执行或验证了 B 分支。

## 官方 protobuf 复用

- [android_env a11y](https://github.com/google-deepmind/android_env/tree/f1f51b4897e8a000bb352784e5350521666140db/android_env/proto/a11y)，commit `f1f51b4897e8a000bb352784e5350521666140db`。
- 复用该目录 8 个 `.proto` 文件：forest、window、tree、node、action、clickable_span、rect、a11y。保留 Apache 2.0 标头，DeepMind Technologies Limited 署名；许可证见 `vendor/licenses/android_env.LICENSE`。
- [TensorFlow v2.20.0 Example](https://github.com/tensorflow/tensorflow/tree/v2.20.0/tensorflow/core/example)：仅 example.proto、feature.proto，Apache 2.0，Google/TensorFlow Authors，见 `vendor/licenses/tensorflow.LICENSE`。
- 官方 proto 原文在 `vendor/protos/`。用 grpcio-tools 1.78.0 生成绑定，运行时 protobuf 6.33.5；生成文件放在 `_vendor` 私有命名空间并修改 Python import 路径，proto 定义不改。无需安装 TensorFlow/android_env 模拟环境。
- `scripts/vendor_protos.py` 是联网再生成辅助脚本；普通安装使用已提交的生成绑定，无需 protoc。再次运行会跟随新的 android_env main，须人工检查版本变更、parser_version 和协议兼容性后采用，不能无审查升级。

## Label Studio 与 SDK

- [完整应用主仓库](https://github.com/HumanSignal/label-studio)，实装 `label-studio==1.23.2`；[该版本 LICENSE](https://github.com/HumanSignal/label-studio/blob/1.23.2/LICENSE)：Apache 2.0。
- [SDK 仓库](https://github.com/HumanSignal/label-studio-sdk)，实装 `label-studio-sdk==2.1.2`；[SDK LICENSE](https://github.com/HumanSignal/label-studio-sdk/blob/master/LICENSE)：Apache 2.0，Heartex, Inc。
- [SDK 文档](https://labelstud.io/guide/sdk)：采用 LabelStudio 客户端。实际阅读安装后的签名与源码：projects.create/get/list、tasks.create/list、annotations.create/update、import_storage.local.create/list。
- 草稿/完整任务/导入使用公开 REST：GET /api/tasks/{id}/、POST /api/tasks/{id}/drafts、DELETE /api/drafts/{id}/、POST /api/projects/{id}/import。测试验证真实响应及 task_ids；不直接读写 LS 内部记录。
- 本地服务官方 CLI，SQLite 数据文件在固定 state/label-studio。仅 SQLite online backup API 用于一致性备份，不改其结构或数据。
- 实际阅读 1.23.2 的 core/argparser.py、core/settings/base.py、io_storages/localfiles/views.py。确认 `--internal-host` 控制监听地址；`LABEL_STUDIO_BASE_DATA_DIR`、`LABEL_STUDIO_DATABASE_NAME`、`LABEL_STUDIO_DJANGO_DB=sqlite` 固定持久化；local-files 不只需要环境变量，还检查项目注册的 LocalFilesImportStorage 权限。
- 所以同时设置 `LABEL_STUDIO_LOCAL_FILES_SERVING_ENABLED=true`、`LABEL_STUDIO_LOCAL_FILES_DOCUMENT_ROOT=<本项目 media>`，通过 SDK 注册 images 子目录，但不 sync 生成图片任务。

## 表单与社区版边界

本项目的 XML 借鉴官方控件和元数据模板，四个 TextArea 固定不同 name、同一个 Image，无 perRegion。
拒绝无需补齐四句，正式必填要求由跨字段校验承担。

- [TextArea](https://labelstud.io/tags/textarea)：editable/transcription、多行、value 与 placeholder 区别；本项目不预填未经确认的 A1。
- [RectangleLabels](https://labelstud.io/tags/rectanglelabels)、[KeyPointLabels](https://labelstud.io/tags/keypointlabels)：百分比几何与 A/B 显式标签。
- [View](https://labelstud.io/tags/view)、[Freeform metadata 模板](https://labelstud.io/templates/freeform_metadata)：分栏与各自独立文本控件；源参考用 Collapse/Panel 折叠。
- [任务导入](https://labelstud.io/guide/tasks)、[导出](https://labelstud.io/guide/export)、[本地素材](https://labelstud.io/guide/storage_local)：原生结果、任务 data 与本地路由；新版本实际源码/响应优先于可能滞后的示例。
- [Frontend](https://labelstud.io/guide/frontend)：独立前端库已弃用，不安装独立 label-studio-frontend npm 包，使用完整 CE 应用。
- [社区版对比](https://labelstud.io/guide/label_studio_compare)：不假定企业审核分配、完整编辑历史或活动审计。本项目采用普通复核项目加固定 checkpoint，仅承诺快照级追踪。
- [Webhooks](https://labelstud.io/guide/webhooks)：未用 webhook 作唯一备份或无丢失审计日志。

服务端与 SDK 已在本机实际启动、建项目、导入、保存、重启、预填复核、导出及恢复测试。
浏览器视觉/交互验收另见 verification，不用 API 成功冒充前端点击式验证。
