# Relational mining report

Observed: 41 source nodes, 406 stored edges:35 observed source temporal dependencies,103 literal within-dataset action-type similarities,268 uncertain feature/source hypotheses. No confirmed intent complementarity, paraphrase equivalence, target similarity, hard negatives or human-approved relations were established. The supported taxonomy is intent_complementarity, paraphrase_equivalence, target_similarity, action_similarity, temporal_dependency, hard_negative, potential_conflict and uncertain_relation; absence of evidence is represented by zero edges, not fabricated positives.

SQLite nodes are indexed by image hash and episode; edges store relation IDs, evidence channel, evidence payload and status. Immutable snapshot: runs/relations_v1/relations.sqlite3 and relations.jsonl. Incremental store: queue/relations.sqlite3. Human reviews append a separate table/channel; they never overwrite publisher or model evidence. Current incremental relation updates are checkpoint/affected-source plans, not an unattended full recomputation service.

No exact duplicates among the41 pilot images. The cosine neighbor index supplies visual similarity hypotheses and uncalibrated text similarity supplies potential paraphrases. Coordinate differences are not used as complementarity labels. One source step gap prevents a fabricated temporal relation. Query/runtime0.477 s excludes interpreter/import startup.

Teacher result:8 retained machine point candidates,8 format/coordinate-valid,0 invalid. No semantic target or functional accuracy measured; no human approvals. First attempt failed in entropy logging after generating an unpersisted batch. Failure code/log are retained; those missing outputs were not reconstructed. Retry succeeded after the logging fix without prompt/parser tuning. First-token entropy is an uncalibrated ranking signal, not semantic confidence; only one model, so disagreement is unavailable.

See relational_utility_design.md for the falsifiable utility hypothesis, matching constraints, intended Weasel paper/code and evidence gates. Gradient utility, marginal validation benefit, exact Weasel reproduction and comparative training remain unrun.

