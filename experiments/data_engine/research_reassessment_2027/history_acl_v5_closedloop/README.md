# AndroidWorld 闭环开发试验

## 12 月 20 日 · 5102 并行安排

5101 在复原重新通过后完成了全部 16 个 CPU 回合。16 个有评分，成功 1 个。原 repair.py 只在等待交接时被停止，旧 repair.exit 因此记录 1。当前以 ac-aw-dual 会话、private/dual.log、private/dual.exit 和两个预检回执为准。运行 `python -B progress_aw.py` 查看。

dual_preflight.py 为每个模板创建独立模拟器，分别使用本机专用的 ADB 和 emulator 端口。每个副本都先通过原来的三个复原检查。这个阶段只用 CPU，与离线推理并行。dual_queue.py 等待 v5 终态、预算、退出码及四卡恢复证明，然后获取 factory_gpu.lock，按注册的物理 UUID 使用 GPU 2 和 3。两张卡的 holder 全程保留。预检失败的副本不能进入策略试验。

- 两个副本均通过时，GPU 2 执行 ContactsAddContact，GPU 3 执行 ExpenseAddSingle。每台各运行两个训练臂和四个条件。每台最长 6,000 秒。若仅一个通过，在该副本上完整运行原 16 个条件，最长 10,800 秒。若均未通过则停止。不会根据得分选择或重跑分支。
- 同一任务的两个臂仍在同一个副本上比较。模板和模拟器绑定，跨种子也同时改变计算后端和精度。应单独报告这些限制。模板数和实例数没有翻倍。
- 结果逐台保存在 private/dual5102/gpu*/private/live-5102 下。收齐 16 个唯一条件并核实两卡退出后，才生成 private/live-5102/summary.json。缺失奖励单列，不填零。每张卡另存恢复回执。独立于 v5 的这一阶段最多 192 次模型决策，保留总资源上限。未执行或仍在运行的部分不得计作实验结果。

以下说明记录早期单卡方案与历史进度。

## 12 月 19 日恢复检查更新

初始队列在 13:52 UTC 经三次检查失败后退出，原因是系统界面和桌面应用反复无响应。没有创建策略回合。原 queue.log、queue.exit、预检日志及校验目录保留。14:08 UTC 启动独立的一轮基础设施修复检查，使用双虚拟核的隔离副本。在预热时打开系统设置，识别和关闭无响应的桌面对话框。保留原来的完整画面、连续帧、前台、数据库及三个任务的复原验证标准。不得将启动失败记作模型失败。

当前会话为 ac-aw-repair 和 ac-aw-recovery。使用 `python -B progress_aw.py` 查看当前阶段、最近一秒逐卡采样、9B 曝光核验数和预计训练结束时间。private/repair.log、private/check-repair-5101.log 记录进展，private/repair.exit 在结束后生成。CPU 试跑仍须全部复原检查通过。GPU 3 优先参与[四卡训练](../history_acl_v5/FOUR_GPU.md)。仅当 CPU 有有效结果、训练队列全部完成且恢复和预算检查通过后才可运行第二个闭环种子。以下为原队列说明。


本目录独立于已登记的 v5 队列。仅本机专用的 API 33 模拟器副本，使用 ADB 15067 和 emulator-5576。原始数据和运行记录位于 private，未提交仓库。终端关闭后 tmux 继续运行，服务器重启、会话被终止或检查失败会中断任务。

## 查看状态

从本目录执行以下只读命令。

```bash
python -B progress_aw.py
tail -n 15 private/queue.log
tail -n 5 private/heartbeat.jsonl
tmux list-sessions
```

- ac-aw-queue 负责排队，每 10 秒记录一次 GPU 采样。ac-aw-boot 和 ac-aw-check 负责第一次冷启动和复原预检。第二次使用 ac-aw-second。
- 预检必须在同一轮通过三个应用任务和独立复核。复原失败可重做整轮，最多三轮。实验开始后不挑选或重抽失败分支。
- CPU 上用种子 5101 试跑。原控制器把未出租显卡出现第二个上下文判为异常。只有 v5 完成且 follow.exit 为 0、恢复验证成功、剩余预算满足检查，才会启动种子 5102 的新副本并准备使用 GPU 3。
- GPU 3 阶段使用与原控制器相同的 factory_gpu.lock 独占锁，并核验物理 UUID。保留已有 holder，只有推理子进程可见 GPU 3，分配器上限 20 GiB。前后用原 snapshot.py 核对四卡。GPU 阶段最长三小时，CPU 阶段最长八小时。无法获取锁或恢复校验失败均停下并留痕。两次运行的计算费用单独记录，未改写 v5 账本。采样无法证明每一时刻利用率都大于零。
- 如需只中止本队列，可在本目录新建 private/STOP。正在进行的初次预检可能仍需要时间退出。不要停止原 holder 或 v5 会话。

## 研究范围

每个种子最多 16 个场景，覆盖 ContactsAddContact 和 ExpenseAddSingle 两种固定合成任务、fixed 和 all_four 两个 Qwen2.5-VL-3B adapter、Haab/Hkab/Taab/Tkab 四种历史条件。H 为完整历史，T 为简写历史，历史键为 action 或 kind，输出键均为 action。每回合最多 12 次贪心解码，最近三步历史。模型只看到目标、当前截图和历史。CPU 为 FP32，GPU 为 BF16，种子和后端相互混杂，不能推断种子或精度的独立效应。

从目标应用首页开始。每组使用同一初始化快照，检查前台、完整页面、连续帧、初始奖励、数据库和页面签名。执行后重新采集画面并调用 AndroidWorld 数据库判定器。重复三次相同动作、无效输出、离开应用或不在允许范围的动作会提前终止。基础设施异常的奖励记为 null。草稿任务只做复原检查，输入框提示信息还未验证。CPU 与 GPU 合计最多 384 次闭环解码，另有四次存档输入冒烟测试。结果为探索性数据，不是完整 AndroidWorld 榜单成绩。

private/live-5101 和 private/live-5102 按分支记录原始请求、输出 token、截图、动作和奖励。每次结束一条轨迹就原子写入 episodes.json，全部跑完后生成 summary.json。每条分支的反事实输入依赖自己实际走过的路径，不能把后续不同界面的逐步差异解读成同一状态上的因果效应。
