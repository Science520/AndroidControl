# When an Empty History Means a New Task
### Measuring Context Dependence in GUI Agents · 15 December 2026 · ACL 2027 / ARR

**建议先写清消融设计如何改变结论。** 中途把缺失日志写成 `none` 会明显增加打开应用的建议。删除字段后，估计的历史收益只剩原来的 36.9%。如实告知进度后还剩多少收益，需另测。先做 U/R 诊断，暂缓训练和下载。

### What we can say in the paper

> Across three training seeds on AndroidControl, changing the no-history baseline from a literal `none` to field omission reduced the estimated advantage of recent history on later steps from 30.86 to 11.39 percentage points. The paired difference was 19.47 points (95% episode bootstrap interval 14.70–24.45). Of 323 net additional demonstration matches, 222 came from pairs in which the model stopped proposing an app launch. The same omission lost 46 matches on 135 seed–step observations where the demonstration began by opening an app.

**What changes the interpretation.** On 553 later states, launch proposals fell from 534 to 25 per 1,659 predictions. Of 509 disappearing launch proposals, 287 still missed the demonstration. Meanwhile, incorrect click proposals increased by 154. The apparent reversal at task start was concentrated in gold launches. On the other 92 starts deletion changed agreement by +1.81 points [−3.06, 6.94]. Standardizing to shared action types reduced the exploratory phase interaction from 29.45 to 13.63 points [6.46, 20.13].

**Decision boundary.** Literal `none` is a training-time start signal. Omission also changes the input format. Neither estimates how much detailed history adds once progress is truthfully specified. No app was launched. Screens cannot establish whether relaunch would reset a task. Earlier internal analyses already noticed the launch pattern. The new evidence is the paired decomposition, the first-step cost and the action-standardized sensitivity.

### Next test

Hold the field and screenshot fixed. Compare **R** (“Earlier actions occurred. Their details are unavailable.”) with **U** (“The action log is unavailable.”). The endpoint is R minus U in later-step demonstration agreement. All 3,318 requests are frozen. No predictions have been generated for them. For detailed history use a separate full-prefix arm sharing R's progress sentence. Replicate with a one-token change on 1,000 frozen episodes. A practical improvement is five points. If only `none` underperforms, restrict the paper to ablation validity. A stronger claim requires an independent replication, a competent second model and, for actual restarts, observed state transitions.

[Aggregate audit](AUDIT.md) · [Proposed figure](figure.pdf) · [Frozen replication](PLAN.md) · [Prior work](RELATED.md) · [Commands](COMMANDS.md)
