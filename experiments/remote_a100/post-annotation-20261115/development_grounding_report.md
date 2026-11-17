# Development grounding — NOT RUN

Observed: Phase 1 failed the previously frozen annotation/evidence gate. All 20 tasks have submissions, but partial functional coverage lacks verified regions on every submission; Task 68 additionally has two annotations and a draft. See annotation_qa_report.md. No eligible inference dataset was released from the new snapshot.

Evaluated examples: **0**. Raw generations, parsed coordinates, hit/miss, point-to-box distances, latency, peak GPU memory, invalid-output rate and confidence intervals: **N/A**, not zero. No prediction overlays exist because no prediction was generated. Original screenshots remain unchanged. Historical 7/10 is not a result for this new batch.

The frozen V2 candidate remains Qwen2.5-VL-3B-Instruct revision 66285546d2b821cf421d4f5eb2576359d3770cd3, absolute processed-pixel points and independent-axis conversion. The original prompt/parser/processor configuration and weight hashes are copied under frozen/. No model load or weight rehash occurred because the preceding gate failed; a future run must reverify weights and GPU allocation before loading.

After human reconciliation: create a new checkpoint; complete visual-identity QA; verify coverage; freeze code/inputs/statistics before predictions; run one original screenshot plus one exact instruction independently. Evaluator-only boxes/notes/actions/trees must be absent from model input and inference-module imports. Record all raw responses, including invalid ones, and use the unchanged parser without repair. Score only afterward in a separate evaluator process. Report episode-macro and item-weighted metrics plus 10,000 episode bootstrap draws with seed 20261114; item Wilson intervals are descriptive only. Repeated states in one episode are not independent samples.

No GPU was allocated or polled. User authorization for development inference is recorded, but it cannot override the explicitly requested prerequisite gate or justify interrupting Pancancer. Future long-running validation must run under tmux with stage logs/exit receipts. No automatic retries, threshold changes or old-ten reruns.
