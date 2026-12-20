# 三组实验完成记录

55 个任务通过恢复检查，累计新增 90,000 次训练曝光、329,300 次生成、42.74 GPU 小时。

差异按百分点计。新字段为同名减异名，新面板为 T 减 H 的匹配差异，训练为对应类型日志臂减完整日志臂。区间为配对种子 t 区间。

|比较|指标|差值|95% 区间|Holm p|符号检验 p|
|---|---|---:|---:|---:|---:|
|Event field|M|15.39|[10.52, 20.26]|0.0006|0.0020|
|Panel R|M|9.61|[6.81, 12.41]|0.0003|0.0020|
|Event aligned|M|-12.75|[-23.26, -2.24]|0.1964|0.0625|
|Event opposite|M|-12.75|[-23.26, -2.24]|0.1964|0.0625|
|Prose aligned|M|-7.63|[-12.82, -2.45]|0.1348|0.0625|
|Prose opposite|M|-7.63|[-12.82, -2.45]|0.1348|0.0625|
|Event field|wrong|-0.41|[-0.64, -0.19]|0.0232|0.0078|
|Panel R|wrong|0.00|[0.00, 0.00]|1.0000|1.0000|
|Event aligned|wrong|0.12|[-0.17, 0.41]|1.0000|0.5000|
|Event opposite|wrong|0.04|[-0.10, 0.17]|1.0000|0.6250|
|Prose aligned|wrong|0.02|[-0.03, 0.07]|1.0000|1.0000|
|Prose opposite|wrong|0.00|[0.00, 0.00]|1.0000|1.0000|

## 解释边界

- event 的 event 能力检查全数通过。
- transfer 有 event 能力检查未通过，该组 event 结果仅供描述。
- T_event_match_complete 未达到预设的迁移改善标准。
- T_event_mismatch_complete 未达到预设的迁移改善标准。
- T_prose_match_complete 未达到预设的迁移改善标准。
- T_prose_mismatch_complete 未达到预设的迁移改善标准。

完整结果见 [contrasts.csv](contrasts.csv)，错误率与分母见 [rates.csv](rates.csv)，逐卡检查见 [restoration.json](restoration.json)。
