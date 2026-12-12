# CPU validation

All 5895 deterministic checks passed. Counts by design are {'P': 19, 'C': 12, 'V': 4, 'F': 4, 'G': 5832, 'R': 24}. Run python validate.py here. Each JSONL row records inputs, intervention, expected and observed values. Most checks enumerate the guard truth table. These are dependent unit tests, not independent episodes.

A naive odds product reaches 27/28 on three copies and crosses 0.85. Grouping by known origin remains at 0.75. A second independent report reaches 0.90. Unknown lineage remains untested. A fixed typist fails substitution even if stable on paraphrase. Full reset cancels earlier evidence. Only the one-query special case was tested. No policy gains, calibrated risk or real-world permissions follow from these examples.
