# P0 · Retrospective Q400 evidence

Start at the [paper index](../../../../bhe_format_controls_q400/PAPER_INDEX.md). This directory is additive. The original run one level up is unchanged. All scores here come from pre-existing generations.

Run `python -B verify_export.py` here, with the NumPy, SciPy and pandas versions listed in the [CPU environment](../../../../bhe_format_controls_q400/requirements.txt). No credentials, models or device access are required. The verifier checks hashes, exact trial multiplicities and cell statistics, all eight paired effects for each contrast, transition margins, overlap denominators and archived draws. The original private joins cannot be reconstructed from this directory. See [inventory](evidence_inventory.md) for limits.

The primary data files are `historical_scores.csv` (121,600), `transfer_scores_anonymized.csv` (1,312) and the overlapping subset `matched41_q400_scores.csv` (12,464). Never sum the subset into its parent. No row number has case meaning. In particular, sorting a trial file cannot restore historical episode pairings. Seed-by-episode linkage was used privately to compute the paired tables. Read [the dictionary](DATA_DICTIONARY.md) before analysis.
