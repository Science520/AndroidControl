# AndroidControl record coverage study

**Closed on 2026-12-21 at 15:20 UTC.** Start with the [paper](paper/main.pdf), [interpretation](REPORT8.md), [archived closeout](FINAL8.md), [claim changes](CHANGES8.md) or [GPU audit](GPU_AUDIT8.md).

## Which protocol applies

1. [Authorization](AUTHORIZATION.md) and [original lock](LOCK8.md) governed B on R. [Original eligibility](PANEL_Q.md) documents the initial fallback.
2. The [owner revision](PANEL_CHANGE.md) superseded that fallback before C. It changed only the frozen feature exclusion. See [panel details](PANEL_Q_AMENDMENT.md), [C decisions](AMENDMENT8.md) and [C input digests](manifestQ.json). The original lock remains unchanged for verification.
3. [D protocol](LOCK_D.md) kept the development gate and the secondary R panel. The gate stopped D after calibration.
4. [Technical recovery](AMENDMENT8_RECOVERY.md) distinguishes the standby that exited from the registered service. The earlier client exit 1 is preserved. The recovery client and terminal audit exited 0. No output was replayed. The original controller was unchanged.

## Audit without GPU or private data

Run `python -B close8.py` in this directory. It reads aggregate files only and checks totals, intervals, sign flips, Holm adjustments, decisions, receipts and budget. The exploratory comparisons in exploratory8.csv were computed after the locked analysis with explore8.py. The paper builds with `bash paper/build.sh` using a cached Tectonic installation or a local LaTeX toolchain.

The B and C counts, gating, paired and seed CSV files accompany the [diagnostic](STAGE_B.md) and [primary](REPORT8.md) reports. The Q analysis is in analyzeQ.py and sectionsQ.py. B uses analyze8.py. Supplementary ratios appear in C_partial.csv. One-sided zero-count reference limits require independence and do not quantify future deployment risk. The two historical R cells have identical prompt tokens and pixel hashes to both v7 control suites on all 277 screens per condition. Evaluation batches differ.

Private operational status from progress8.py is a saved terminal sample once the driver closes. It is not live utilization after closure. All identifiers, private histories, raw replies, images and adapters remain outside the public analysis package except for the sealed one-way episode digests.
