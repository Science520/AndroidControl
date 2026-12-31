# Q400 paper evidence

Read the [combined results](PAPER_RESULTS.md), [Chinese summary](SUMMARY_ZH.md) and [claim checklist](CLAIMS.md). For one small download, [paper_summary.json](paper_summary.json) contains the manuscript estimates and counts as tables with columns and data. The figures use the [same inputs](results/20261231T042431Z-1d1f/figures). All populations are from the same previously studied adaptation panel. No terminal or per-action execution result is measured.

## Map of evidence

| Question | Where to read | How to reproduce the value |
|---|---|---|
| How many screens contributed? | [P0 inventory](../bhe_history_transfer_q400/results/20261230T160011Z-c8d4/paper_export/evidence_inventory.md) and [eligibility](../bhe_history_transfer_q400/results/20261230T160011Z-c8d4/paper_export/eligibility_by_tap_count.csv) | Sum candidates and retained. The dot products with tap count give 470 and 44. |
| Does eligibility remove JSON failures? | [Archived cells](../bhe_history_transfer_q400/results/20261230T160011Z-c8d4/paper_export/summary.csv) and [selection](../bhe_history_transfer_q400/results/20261230T160011Z-c8d4/paper_export/selection.csv) | V9 or GR, F, Q4/Q7, I. Compare named with other and rest separately. |
| Can grammar and BHE repair the same reply? | [Repair overlap](../bhe_history_transfer_q400/results/20261230T160011Z-c8d4/paper_export/repair_pooled.csv) | GR Sham-free failures or invalids, matched by seed, screen and prompt. Check the endpoint before interpreting the denominator. |
| What does the new notation contrast measure? | [Focal effects](results/20261231T042431Z-1d1f/focal.csv) | L rows, M on tap, TJ minus TP. K rows, E on all, IN minus OUT. The second row for each test subtracts Z from S. |
| Are agreement and syntax affected together? | [Cell totals](results/20261231T042431Z-1d1f/summary.csv), [changes](results/20261231T042431Z-1d1f/contrasts.csv) and [transitions](results/20261231T042431Z-1d1f/transitions_pooled.csv) | Compare Y, A, I, M, E, filtered and W on the same population. Read changes in the specified direction. |
| Are repeated inputs stable? | [Identity](results/20261231T042431Z-1d1f/input_identity.csv), [drift](results/20261231T042431Z-1d1f/anchor_suffix_drift.csv), [lengths](results/20261231T042431Z-1d1f/lengths.csv) | Compare same-input changes against same-input trials. Repeated anchors use different runs. |
| Which decisions were frozen? | [Protocol](protocol.md), [manifest](results/20261231T042431Z-1d1f/freeze.json) and [runtime](results/20261231T042431Z-1d1f/runtime.csv) | The private manifest commits to the ordered signatures and schedule. The released subset omits identifiers. |

### Manuscript files

- [Short subsection](results/20261231T042431Z-1d1f/subsection.tex), [appendix](results/20261231T042431Z-1d1f/appendix.tex), [editable tables](results/20261231T042431Z-1d1f/tables.tex). Load booktabs and graphicx. The fragments use no fixed table or section numbers. No paper source was edited.
- Selection [PDF](results/20261231T042431Z-1d1f/figures/selection.pdf) · [PNG](results/20261231T042431Z-1d1f/figures/selection.png). Tap deletion and naming [PDF](results/20261231T042431Z-1d1f/figures/deletion.pdf) · [PNG](results/20261231T042431Z-1d1f/figures/deletion.png). Status placement [PDF](results/20261231T042431Z-1d1f/figures/placement.pdf) · [PNG](results/20261231T042431Z-1d1f/figures/placement.png).
- [All P0 trial and paired tables](../bhe_history_transfer_q400/results/20261230T160011Z-c8d4/paper_export), [P1 trial indicators](results/20261231T042431Z-1d1f/trial_scores.csv), [P1 per-seed counts](results/20261231T042431Z-1d1f/per_seed.csv), [focal draws](results/20261231T042431Z-1d1f/focal_draws.csv). The shared [dictionary](../bhe_history_transfer_q400/results/20261230T160011Z-c8d4/paper_export/DATA_DICTIONARY.md) defines the signs, denominators and privacy limits.

### CPU reproduction

Start in this directory with Python 3.13. Use an environment with the packages in requirements.txt. Installation is optional if already provisioned. Offline verification makes no network requests.

```sh
python -B ../bhe_history_transfer_q400/results/20261230T160011Z-c8d4/paper_export/verify_export.py
python -B verify_paper.py
sha256sum -c SHA256SUMS
(cd ../bhe_history_transfer_q400/results/20261230T160011Z-c8d4/paper_export && sha256sum -c SHA256SUMS)
python -B templates.py
python -B plot.py ../../../../../q400-redraw
```

Expect PASS P0 with 122,912 original rows and 12,464 matched Q rows. The combined verifier runs P0 and prints PASS P1 with 35,952 new rows. The final two commands print invented illustrations and redraw the three plots into a separate folder. Use a writable folder outside this tree. Checksums cover all supplied files except each list itself. Verification checks published marginal tables, all paired seed statistics, transition accounting, archived and focal intervals, figure inputs, and manuscript data. It cannot re-decode private outputs or recreate the confidential case joins.

### Code and original evidence

[Templates](templates.py), [preparation](prepare.py), [worker](infer.py), [scoring](scoring.py), [historical recovery](recover.py), [estimators](analysis.py), [pairing](pairs.py), [table builder](export.py), [supplement](supplement.py), [independent site checks](check_private.py), [timing](runtime.py), [plots](plot.py), [paper tables](manuscript.py) and [CPU verifier](verify_paper.py) are included. The inference worker requires site authorization, CONTROL_PRIVATE pointing to the restricted run, the archived v9 environment and an external managed supervisor. No controller, assignment, private input, secret, model or operational state is distributed. Do not replay a historical registration.

Original studies in the full repository are [v9](../history_acl_v9/protocol9.md), [Grammar](../bhe_grammar_q400/results/20261230T100742Z-a21e/REPORT.md) and [named history](../bhe_history_transfer_q400/results/20261230T160011Z-c8d4/REPORT.md). These links are contextual only. The two new directories suffice for public numerical verification.
