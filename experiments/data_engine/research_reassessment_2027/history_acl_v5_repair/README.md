# AndroidWorld 与 Gemma 3 4B 的隔离诊断

本目录依赖同一工作区的 `../history_acl_v5`、其私有权重、虚拟环境、模拟器镜像和 AndroidWorld 代码。全部从本目录运行。脚本不写回 v5 控制器、登记文件、论文或结果。原始图像、设备树和运行日志只保留在忽略提交的 `private/`。实验登记状态以原控制器为准。

## Gemma

```bash
bash gemma.sh --diagnose
bash gemma.sh --smoke
bash gemma.sh --check-controls
python3 -B -m unittest -v test_repair
```

- `--diagnose` 从原始生成重算开发门槛并核对原评分，生成 `gemma_gate.json`。两次开发分别为种子 501 的 3,200 样本和 502 的 3,400 样本，各有 1,200 条开发输出。
- `--smoke` 用本地 fast tokenizer、原图像处理器、Gemma 3 4B IT 与第 850 步的 68 个 LoRA 模块在 CPU 做 FP32 贪心解码。先核对权重校验和、开发首样本的 token ID、图像张量和视觉位置，再检查 D-ab、Hkkb 能否产出合法动作。此项只检查接口。
- 种子 502 的 1,200 条回复格式均合法。无历史的 action 和 kind 各严格匹配 38/200，点击各匹配 17/145，均低于预设的 47.5% 和 30%。完整历史分别匹配 122/400 和 120/400，低于 54.67%。无历史两列各有 92 条在点击参考样本上预测点击，其中 73 条横坐标恰为 0.5。坐标集中是诊断线索，尚无内部机制证据。两次均未达到 v5 资格，不能把可推理当作通过门槛。
- `--check-controls` 在同一张存档的 Expense 引导页上做五个控件选择测试。本次命中英语、中文、下一步、缅甸语，漏掉搜索。这个 4/5 只适合用作工程回归检查。

### 单次调用

本目录已提供 `request.json`。图像与 XML 路径相对请求文件。下列示例使用已有开发截图。

```json
{
  "image": "../history_acl_v5/private/com.arduia.expense.png",
  "xml": "../history_acl_v5/private/com.arduia.expense.xml",
  "goal": "Choose the United States English option",
  "history": [],
  "cell": "D-ab",
  "key": "kind"
}
```

```bash
bash gemma.sh --request request.json
bash gemma.sh --controls request.json
```

第一条走截图与 LoRA 路径，忽略 xml 和 key。cell 可用 D-ab、D-kb，或者 H/T 加历史键 a/k、输出键 a/k 和 b，如 Haab。history 最多三条完整动作。D 无历史、H 完整历史、T 简写历史。第二条显式停用 LoRA，基础模型根据目标和 XML 控件文本为候选字母打分。只用图片尺寸校验边界，要求同一屏的竖屏 XML、1 到 25 个可点击候选。输出所选矩形中心的归一化坐标或 abstain。该路径增加了信息来源，不能并入纯截图基准。两条命令都只输出建议，不触发设备操作。

## AndroidWorld

```bash
# 终端一，保留前台进程。每次使用新的临时副本
bash boot.sh

# 终端二，在第一终端输出 isolated clone 并启动模拟器后执行
bash android.sh
# 使用本次 start 行打印的目录名替换示例中的 RUN
python3 -B verify_resets.py private/RUN
bash stop.sh
```

启动器使用独立临时 HOME 和 AVD、ADB 服务 15067、emulator-5576、SwiftShader 软件渲染和 90 分钟上限。没有 KVM，冷启动及后台服务稳定可能耗时较长。只使用一次性副本，不能对真实设备运行。若模拟器已自动退出则无需再次停止。重新测试应先停止旧副本。

原来的联系人 VIEW intent 在此镜像可解析到短信应用。这里显式打开指定 Activity，处理首次权限和帮助页面，在采样前通过系统设置隐藏动态状态栏图标与时钟。焦点与首页标志必须匹配。每项初始化后先检查官方任务的初始奖励为 0，再保存应用快照，两次分别恢复并启动。每次检查目标包前台、UI 元素签名、任务相关数据库行签名和未经裁切的 1080×2400 RGB。每次恢复先等待完整首页。联系人页需同时出现搜索栏、空列表提示、底部导航和新建按钮。再等待 12 秒并重新抓取界面树，间隔至少 4 秒抓两帧，两帧不一致即失败。独立脚本重读 12 份原始像素数组和 6 份 XML，验证 XML 哈希、页面标志、逐像素差及日志里的签名、焦点、初始奖励和任务完成记录。数据库和焦点由在线脚本读取，离线只核对记录值。

这里检查的是重复起点。AndroidWorld 的应用快照不包含所有系统服务，例如联系人提供程序需另查。UIAutomator XML 代替完整无障碍接口时可能缺少输入框提示信息，草稿正例仍需单独校验。没有把复原结果计为模型闭环任务成功率。

### 运行条件和故障分析

- 复用原项目的英文 API 33 镜像，在一次性副本中开启飞行模式、勿扰模式，关闭动态状态栏内容、动效和通知音。副本内将四个虚拟 CPU 核减为两个，停用搜索、日历、照片及 Android System Intelligence 相关后台包。主机 CPU 配置不变。模拟器初次预热发生过系统框架重启，手动处理过卡顿弹窗。最终测量在已预热副本内自动完成。尚未从第二份冷启动镜像复现。
- 原检查中两项联系人任务分别有 1,906,812 和 1,906,924 个像素不一致，记账有 624 个。原 VIEW 路由、首次提示、动态系统图标、界面尚未渲染完成，以及 dumpsys window 的历史 ANR 记录都会干扰比较。当前只读取 dumpsys window displays。未对各故障做单独归因实验。
- 调试记录保留在 private 下。较早一次 check-20261219-080345 已修复记账任务，两个联系人任务仍各差 476,337 个像素。旧的界面树只有 11 个节点，其中已有创建按钮。新判据会拒绝这类半加载页面。不同轮次的成功样本不会拼接。

### 同一轮验证结果

2026-12-19 08:13:54 至 08:27:00 UTC，本次运行 `private/check-20261219-081354` 的 ContactsAddContact、ContactsNewContactDraft 和 ExpenseAddSingle 均通过，两次恢复间的差异像素分别为 0、0、0。三项初始奖励均为 0。各项两份 XML 逐字节相同。完整哈希见 `reset_summary.json`。在本工作区可直接复算。

```bash
python3 -B verify_resets.py private/check-20261219-081354
```

结果复核完成后执行 emu kill，模拟器在退出阶段报段错误，启动进程退出码 139。专用 QEMU 与 ADB 已退出，15067、5576、5577 均无监听，临时镜像已清理。原 ADB 服务保留。该退出异常仍需跟进，不能据此声称冷启动到退出全程无故障。
