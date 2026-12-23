# AndroidControl 实验恢复指南

这份指南用于原服务器退役后的复核与推理。所有命令从 AndroidControl 仓库根目录运行。GitHub 保存程序、论文、统计量和实验目录索引。逐条数据、屏幕、模型和训练状态保存在 Science520 的两个私有 Hugging Face 仓库中。

- [模型和优化器状态](https://huggingface.co/Science520/AndroidControl-adapters/tree/main) 的 `adapter-index.json` 记录已提交的相对路径、大小和 SHA-256。`tower-index.json` 单独列出两个早期模型。
- [数据和实验记录](https://huggingface.co/datasets/Science520/AndroidControl-reproduction/tree/main) 的 `dataset-index.json` 给出每个压缩包的成员路径、字节数和 SHA-256。
- [原始目录索引](directories.csv) 覆盖生成索引时 Git 已跟踪的目录和文件数。[适配器清单](adapter-inventory.csv) 是第一轮本地扫描的快照，包含中间检查点。扫描后新增的模型以远端索引为准。清单中的模型数量不能解释为独立训练次数。
- [v9 论文](../experiments/data_engine/research_reassessment_2027/history_acl_v9/paper/main.pdf) 和 [实验设计](../experiments/data_engine/research_reassessment_2027/history_acl_v9/LOCK9.md) 给出样本、检验及停止条件。

## 只复核结论

无需 GPU 或私有数据。使用独立 Python 环境。完整记录见 [分析环境](analysis-environment.txt)。

```bash
python3.13 -m venv .venv-replay
source .venv-replay/bin/activate
python -m pip install numpy==2.3.5 pandas==2.3.3 scipy==1.16.3 huggingface-hub==2.3.0
python -B reproduction/replay.py
```

脚本从种子计数重算 Qwen A1–A4 及已完成的跨模型检验，核对已提交的 JSON。Qwen 的四个效应量依次是 −6.8125、−23.1250、+6.484375 和 +12.78125 个百分点。

## 从逐条评分恢复统计表

使用有权读取两个仓库的账号。通过交互登录提供只读令牌。不要将令牌写入项目。建议把解包目录放在 Git 仓库外，避免以后误提交。

```bash
hf auth login
DEST="$HOME/androidcontrol-restored"
python -B reproduction/restore.py dataset --root "$DEST" --match 00-panels --match 03-traces-history_acl_v9-
OPENBLAS_NUM_THREADS=1 python -B reproduction/replay.py --scores "$DEST"
```

此步骤在临时目录重建 283,648 条记录对应的四张表。它使用已有评分，不会重新生成模型回复。Hub 每次下载会固定并打印一个提交号。复现同一快照时为每个仓库分别传入 `--revision`。相同内容可重复恢复，遇到不同内容的同名文件会停下。旧脚本中的绝对路径可能属于已退役的服务器，恢复时以原仓库相对路径为准。

## 直接使用 Qwen 适配器

以下示例恢复种子 5116、Full、步骤 3000。先继续使用上面的下载环境。示例只需要一个像素分片。换到其他屏幕时下载对应的 Q2 分片，或者将匹配串缩短为 `09-pixels-v9-Q2` 下载全组。

```bash
python -B reproduction/restore.py model --root "$DEST" --match /acl9_bc00_1_0/3000/
python -B reproduction/restore.py dataset --root "$DEST" --match 01-inputs- --match 09-pixels-v9-Q2-0000
BASE="$HOME/androidcontrol-base/qwen25vl3b"
hf download Qwen/Qwen2.5-VL-3B-Instruct --revision 66285546d2b821cf421d4f5eb2576359d3770cd3 --local-dir "$BASE"
```

推理使用单独的 Python 3.12 环境。参见 [Qwen 环境](qwen-environment.txt)，按设备选择兼容的 PyTorch 构建。使用脚本显式传入基座路径，避免适配器配置里的原机绝对路径。

```bash
python3.12 -m venv .venv-qwen
source .venv-qwen/bin/activate
python -m pip install torch==2.6.0 torchvision==0.21.0 transformers==4.51.3 peft==0.15.2 accelerate==1.6.0 numpy==2.2.5 pillow==11.2.1
python -B reproduction/predict.py --root "$DEST" --base "$BASE" --index 0
```

默认在 CPU 上运行。已分配可用 GPU 时可传 `--device cuda`。原实验使用 BF16、SDPA、贪心解码、最多 96 个新 token 和批量 8。这里是单条推理。硬件、精度与填充可能影响逐 token 一致性。若同时恢复了逐条输出，脚本会比较生成文本。换适配器时传 `--adapter bc00-1/acl9_bc00_1_1/3000` 这样的相对目录。输入序号为 0 到 4399。

## 完整备份的使用

回到下载环境。先查看各个对象的实际大小。缓存、压缩包和展开后的像素张量会同时占用磁盘，完整恢复建议留出至少 150 GB，基座另计。

```bash
source .venv-replay/bin/activate
python -B reproduction/restore.py dataset --list
python -B reproduction/restore.py model --states --list
python -B reproduction/restore.py model --root "$DEST" --states
python -B reproduction/restore.py model --root "$DEST" --towers
python -B reproduction/restore.py dataset --root "$DEST"
```

默认模型下载跳过 `state.pt`。恢复训练还需匹配父模型、优化器、调度器、随机状态和训练计划。并非每个适配器都保存优化器。不要反序列化来源不可信的 PT 或 Pickle。恢复程序仅复制和校验文件。旧工作目录中 v7 和 v8 的 R 像素目录指向 v6 的同名目录，需要旧版路径时在恢复目录下重建该相对链接。基础模型按原发布渠道获取，权重不重复分发。GLM 与 Gemma 环境分别记录在 [GLM](glm-environment.txt) 和 [Gemma](gemma-environment.txt)，版本及来源见 [模型清单](../experiments/data_engine/research_reassessment_2027/history_acl_v9/assets9.json)。

| 数据分片前缀 | 用途 |
|---|---|
| 00、01 | 划分、标签、样本、索引、计划、评测输入、家族实验输入 |
| 02 | 跨模型已通过审核批次的训练轨迹、生成及评分 |
| 03 | 早期至 v9 的逐批输出、评分、训练记录及补充分析 |
| 04 | 训练输入、每个种子的预编码数据 |
| 05 | 实验子集引用的屏幕，跨分片去重。v9 优先查找 v9-train、v9-dev 和 v9-rep |
| 06–08 | 早期派生数据、特征、划分与分析 |
| 09 | Qwen 可直接使用的预处理像素，含训练、开发和不同评测面板 |

在 `history_acl_v9/private` 下，bp 是父模型，bc 是 Qwen 的 64 个续训。frg、fre、frt 分别对应 GLM、Gemma、UI-TARS。H、T、I、Z、S 对应 Full、Deletion、Insertion、Both、Sham。Sw、So、SC 分别为只改间距、只改顺序、输入与答案同时改间距。每批具体配对在 `launch.json` 的 tasks 中。已产出适配器不代表该批评测已通过。完整结论以 Git 中的 decision 和正式计数表为准，避免将分批快照与最终表重复相加。

本备份不包含整套原始上游数据、封存测试集、第三方基座权重、完整虚拟环境、服务器凭证或运行中的 GPU 租约。原调度入口依赖原集群资源控制器。迁移到新平台时先完成离线复核和推理，再按当地作业系统配置训练与评测。不要重放旧租约或把旧状态视为新机器上正在运行的进程。

## 如何判断哪些内容已经上传

[Hugging Face 备份进度](https://huggingface.co/datasets/Science520/AndroidControl-reproduction/blob/main/backup-status.json) 记录最后核验的 UTC 时间、已保存的权重数、训练状态数、待传分片数和运行阶段。备份期间约每十分钟更新一次。若服务器被回收，最后的状态记录可能早于最后一次传输，请以两个仓库各自最新的索引为准。

登录后运行 `python -B reproduction/coverage_check.py` 可直接对照 Git 初始清单和 Hub 两份索引，不下载权重。清单中的 556 份适配器包括同一训练过程的多个步骤。缺少初始权重或配置时返回 1，哈希不符时报错。训练状态单列统计。旧实验只有一部分目录保留了种子和训练条件，未知字段在清单中留空。

在 2026 年 12 月 23 日的恢复演练中，使用从私有仓库重新下载的 v9 评分记录复核了四张表和主检验。另一项测试使用重新下载的种子 5116 Full 适配器、原始 Qwen 基座和本地缓存的首个屏幕张量，在 CPU 生成了与归档回复一致的文本。单条测试只验证该恢复路径。
