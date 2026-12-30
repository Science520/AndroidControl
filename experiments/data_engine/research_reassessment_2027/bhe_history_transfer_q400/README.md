# Q400 history transfer

This exploratory extension preserves the [grammar study](../bhe_grammar_q400/README.md), v9 checkpoints and manuscript. All work is local. No new training, publication, test access or uploads.

**Start with the [report](results/20261230T160011Z-c8d4/REPORT.md)** and the [ACL subsection](results/20261230T160011Z-c8d4/ACL.md). See [protocol](protocol.md), [source mapping and examples](sources.md), and [dated freeze](results/20261230T160011Z-c8d4/freeze.json). All generated tables and figures use the same run directory.

## CPU verification

From this directory in the authorized workspace, use a subshell to avoid modifying the interactive environment. No GPU command is required to check results.

```bash
(
  export BHE_RUN=20261230T160011Z-c8d4
  source env.sh
  "$CY" -B verify.py
  "$CY" -B verify.py --private
  "$QY" -B check_scores.py
)
```

The first command checks the local study bundle including the freeze, matched denominators, rates, paired differences, t intervals, Holm and runtime. The second verifies the private hashes, worker and switch evidence, raw batches, all metric totals and all 10,000 draws for each estimate with a second implementation. The third independently decodes and scores each sealed reply and checks synthetic boundary cases. Raw files reside outside the repository in the run-specific directory under `.bhe_transfer` beside AndroidControl. They contain sensitive histories, hashes, replies, logs, GPU registration and bootstrap draws. Preserve their restrictive permissions. Only derived tables and redacted examples appear in this study directory.

## Execution record

1. CPU `eligibility.py` checks all prior actions and pre-tap observations. Qwen environment `audit.py` checks model lineage, all 400 screens and the frozen v9 inputs. `templates.py` checks and tokenizes R and eligible N. All four templates are implemented. Missing outcome evidence disabled O and NO before inference.
2. The unchanged `devices.py` from the grammar runner checked a fresh registration on the existing pod. `execute.py freeze` recorded the code and inputs. The machine-specific registration is historical evidence only. Never replay a prior assignment. Guards check ownership, host, boot, identity, contexts, UUID and return. The controller retains the exact holder process with a reversible suspension and a watchdog.
3. `run.sh` invoked `execute.py` for the technical smoke and production. `infer.py` cached model weights and pixels per worker. The order and GPU map are in the freeze and production settings. `score_run.py` ran separately after seal. `analyze.py` produced the seed tables and crossed sensitivity analysis. `runtime.py` summarizes monitoring. `plot.py` creates the PDF and PNG from paired estimates and seed data.
4. `coverage.json` counts actions, taps and the first reason for exclusion. `cases.json` maps zero-based v9 indices and existing episode hashes to every exclusion. `lengths.csv` contains unpadded token counts, including visual tokens, and within-case deltas. Empty N fields mean ineligible. `matching.json` and `audit.json` record the identity checks. `adapters.json` and `environment.json` pin model and environment provenance.
5. In CSVs `extra` means surplus, `filtered` means Y after stripping extra fields, W means valid disagreement and `truncated` means cap. Rate columns are fractions. In `paired_seeds.csv`, condition columns give counts and percentages, while contrast columns give differences in counts and percentage points. Gaps are Z minus S. Only d_S and D carry hypothesis tests. Bootstrap limits are sensitivity intervals. Hours through holder return include load and verification. Utilization is sampled at one-second intervals, so it cannot certify uninterrupted utilization.
