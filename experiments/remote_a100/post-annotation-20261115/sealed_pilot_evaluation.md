# Sealed pilot evaluation — BLOCKED / NOT RUN

Observed: no pilot inference or target-label inspection was performed in this stage. Development QA has not passed and explicit pilot release approval has not been supplied. No pilot metrics exist for this run; report all as N/A.

Historical expected checkpoint: 6d37189251d73eaa51bd217f6f803b0a7525dfc0a2f108c7bddae7fa9dda36bb; 19 approved groups, 76 instructions, 15 episodes, Task 2 rejected. These are prior recorded expectations, **not a fresh revalidation**. Actual checkpoint contents and hashes must be revalidated only after release approval, before inference.

Deferred evaluation plan (not executed): use one screenshot and one instruction per call; keep all four variants grouped for splits. Reuse audited metric semantics in experiments/pilot_20/protocol.py: Target Hit Rate averages intended hits; Pair Joint Accuracy requires all four variants correct; Intent Switch Accuracy averages joint correctness of (A1,B1) and (A2,B2); Paraphrase Consistency averages joint correctness for (A1,A2) and (B1,B2). These consistency metrics require correct targets, not merely identical wrong coordinates. Invalid Action Rate counts invalid outputs; per-contrast results and episode-cluster bootstrap intervals accompany pooled results. Freeze exact implementation before predictions, retain invalid outputs, and never tune model/prompt on this sealed set.

Functional annotations must not be invented from existing pilot visual boxes. No historical targets/checkpoints/reports were modified. The pilot remains sealed.
