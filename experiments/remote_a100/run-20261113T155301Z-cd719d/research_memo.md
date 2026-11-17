# Research interpretation

The relational utility hypothesis remains **untested**. There are no model-generated predictions, measured performance values, learning curves, or training results in this run. Null/N/A is not zero.

This run establishes a remote human-review workflow with explicit source-version lineage, tested approval gates, preserved originals, and a verified empty approved-only dataset. It does not establish that relationship preservation improves GUI grounding, generalization, or data efficiency.

Required sequence: complete human decisions; freeze and validate eligible data; confirm storage quota and GPU allocation/holder identities; download pinned weights with file verification; validate an isolated inference environment and native prompt/coordinate adapters on development-only inputs; then run zero-shot evaluation on four independent instructions per group. Bootstrap episodes rather than treating variants as independent samples. Preserve invalid outputs and abstentions separately and document any legacy metric convention.

Only after successful zero-shot results are personally reviewed may training feasibility proceed. Keep whole group/episode/duplicate components in one partition, exclude final test data from training, and match actual token budgets and image exposure across conditions. If the pilot cannot support independent partitions, report that limitation and perform only an authorized training-pipeline smoke test after prerequisites. No large-scale training is scheduled.
