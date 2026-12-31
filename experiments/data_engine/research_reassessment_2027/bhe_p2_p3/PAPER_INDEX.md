# BHE P2 and P3 · interim methods and input audit

**In progress.** This snapshot documents the design and technical checks. It contains no new performance estimates. At 12:44 UTC on 31 December 2026, private shards held 216,356 of 239,784 planned new replies. The remaining 23,428 were Qwen rows. Concurrent device use interrupted generation. Retain completed batches and revalidate assignment before resuming missing batches. No scores are joined until sealing.

- [Design](protocol.md) and [limitations](limitations.md)
- [Run directory](results/20261231T074903Z-c0f1/) with the [effective freeze](results/20261231T074903Z-c0f1/freeze2.json), [selection](results/20261231T074903Z-c0f1/selection.csv), [overlap](results/20261231T074903Z-c0f1/exposure_audit.csv), [model inventory](results/20261231T074903Z-c0f1/model_inventory.csv) and [online gate](results/20261231T074903Z-c0f1/online/README.md)
- [Archived P1](../bhe_format_controls_q400/PAPER_INDEX.md) contributed 35,296 previously generated observations to the planned comparison. Keep these separate from new responses.

From this directory, use Python 3.11 or later. The design check uses only the standard library.

```sh
python -B verify_design.py
sha256sum -c SHA256SUMS
```

The initial technical check encountered unresolved generation defaults in two Transformers 5.x loaders. The effective freeze records a change to read the native default beam count and repetition penalty and adds the CPU scoring script. No treatment or statistical slot changed. All four models passed technical smoke. The smoke counts exclude eight additional single-row comparisons from the 1,152 batched responses. Technical checks are not accuracy estimates. The private controller, device records, model assets, datasets, identifiers and predictions are intentionally excluded. The site-dependent code documents provenance and inference and needs the approved local infrastructure. No redistribution rights for third-party artifacts are conveyed.

本阶段仅公开方案、输入与技术核验。外部面板只有 57 例，全部有历史点击。真实反馈和在线成功率均未测试。正式推理尚未结束，请勿将计划数当作完成数。
