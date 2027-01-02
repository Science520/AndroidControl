# When Action Logs Look Like Commands · P2 and P3

**Complete offline grid, 2 January 2027.** All 26 paired training parents are included. The first snapshot contained 216,356 new replies. The continuation added 23,428 without replacing prior scores. The online pilot did not pass isolation checks. No online estimate is available.

Start with the [results](PAPER_RESULTS.md), [machine-readable summary](paper_summary.json), [claim decisions](CLAIMS.md) or [中文摘要](SUMMARY_ZH.md). The [run](results/20261231T074903Z-c0f1/) contains every aggregate listed below. The [design](protocol.md), [deviations](deviations.md), [limits](limitations.md), [dictionary](DATA_DICTIONARY.md) and [withheld inventory](withheld.json) specify how to read them.

## Reproduce on CPU

From this directory, use Python 3.13 with the versions in [requirements.txt](requirements.txt). No data, accelerator, credentials or network are needed with dependencies installed.

```sh
python -B verify_paper.py
```

Expect PASS with 239784 new and 35296 reused. The [audit](AUDIT.md) describes coverage. Optional independent design check, checksum check and new rendering outside the inventory follow.

```sh
python -B verify_design.py
sha256sum -c SHA256SUMS
python -B plot.py ../p23-preview
```

The verifier regenerates manuscript text, tables, summary and figure data in memory. The study uses the earlier [v9 lock](../history_acl_v9/LOCK9.md), [P0 evidence](../bhe_history_transfer_q400/results/20261230T160011Z-c8d4/paper_export/README.md), [P1 controls](../bhe_format_controls_q400/PAPER_INDEX.md) and [grammar comparison](../bhe_grammar_q400/results/20261230T100742Z-a21e/REPORT.md). These links are context only.

## File map

- The [continuation](results/20261231T074903Z-c0f1/continuation.json), [reconciliation](results/20261231T074903Z-c0f1/reconciliation.csv) and [shared device checks](results/20261231T074903Z-c0f1/shared_checks.csv) describe the completion of the interrupted grid. The original run identifier is retained for pairing. See deviations.md for the separate scheduling decision after inspecting the partial evidence. The additional source infer_shared.py uses the same decoding, order, input and score definitions as infer.py.

- [Coverage](results/20261231T074903Z-c0f1/coverage.csv), pairs, snapshot and all_observed separate generated, reused and unpaired responses. Freeze manifests, model inventory and commitments, selection, overlap, exposure audit, exclusion reasons, input identity and format lengths document construction.
- [Seed counts](results/20261231T074903Z-c0f1/per_seed.csv), [summary](results/20261231T074903Z-c0f1/summary.csv), factorial_cells, spelling_errors, subsets and subgroups describe the paired analysis. [Focal](results/20261231T074903Z-c0f1/focal.csv), corrections, [contrasts](results/20261231T074903Z-c0f1/contrasts.csv), schema_effects, sensitivity and percentiles.npz give the estimates and uncertainty. Transitions and changes give paired counts. Anchor drift and determinism audit repeated inputs. Runtime, elapsed, failures and technical checks account for resource use. [Online feasibility](results/20261231T074903Z-c0f1/online/README.md) is separate.
- [Subsection](results/20261231T074903Z-c0f1/subsection.tex), [appendix](results/20261231T074903Z-c0f1/appendix.tex), [tables](results/20261231T074903Z-c0f1/tables.tex) and [captions](results/20261231T074903Z-c0f1/figures.tex) use ACL with booktabs, graphicx and amsmath. Include from the run directory. See [forest](results/20261231T074903Z-c0f1/figures/forest.pdf) and [schema](results/20261231T074903Z-c0f1/figures/schema.pdf) with same-stem PNG and CSV files. Edit plot.py and paper.py to reproduce the artifacts.
- Private reconstruction requires licensed sources and the original checkpoints. Study, revisions and precheck define resources. Exposure, panels, formats, prepare, grid and batchcheck construct inputs. Freeze and infer define generation. Seal, interruption, seal_recovered, verify_block and snapshot handle complete and interrupted coverage. Measure, score_block, scoring and anchors check references. Contrasts, aggregate, accounting and build_snapshot produce numerical evidence. The study-specific private environment and device controller are intentionally absent. Only the public audit is standalone.
