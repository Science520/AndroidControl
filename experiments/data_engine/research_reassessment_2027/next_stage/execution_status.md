# Execution status

27 November 2026, 12:06 UTC. **Nothing is running.** No GPU job, no download, no extraction. The ECHO holder is on all four GPUs and verified.

## By stage

| Stage | Item | Status | Evidence |
|---|---|---|---|
| 0 | Repository, checkpoints, code hashes, GPU and lease state audited | Completed | all earlier leases have restoration reports; `lora/` artefacts unchanged |
| 1 | Novelty audit (98 papers in the matrix) | Completed, by a search agent; **not re-read by me** | `research_novelty_audit.md`, `related_work_matrix.csv` |
| 1 | GUIOdyssey inspected (version, licence, schema, splits) | Completed | `gui_odyssey_schema_audit.md` |
| 1 | GUIOdyssey downloaded and verified | Completed: 86.3 GiB of screenshots (9 of 9 checksums), 4,102 eligible annotation files (all hashes) | `gui_odyssey_acquisition_report.md` |
| 1 | Wrong-instruction implementation and CPU tests | Completed: 2,760 prompts checked, pairing reproduced byte-identically | `wrong_instruction_protocol.md` |
| 2 | Protocol frozen | Completed before any inference | same |
| 2 | Smoke test | Completed: 360 generations, all gates passed | `runs/wi_20261127a_smoke/run_check.json` |
| 2 | Full wrong-instruction run | **Completed: 21 of 21 cells, 14,490 generations, all gates passed** | `wrong_instruction_results.md`, `runs/wi_20261127a/` (read-only, with manifest) |
| 2 | ECHO restored and verified after each lease | Completed, twice | `GPU_restoration_report.md` |
| 3 | GUIOdyssey adapter to the common schema | Completed: 62,079 steps, no unmappable action | `common/records_eligible.jsonl` |
| 3 | Leakage-safe split | Completed: all four official tests sealed; development split of 200 episodes | `gui_odyssey_split_integrity.md` |
| 3 | Support for each input condition | Completed: every condition can be built for every step | `gui_odyssey_context_feasibility.md` |
| 3 | Eligible screenshots extracted and checked | Completed: 62,079 of 62,079, none sealed | `audit/extraction_audit.json` |
| 4 | Analysis of all results | Completed | `statistical_analysis.md` |
| 4 | Decision on a second-dataset training run | **Decided: not launched.** Prepared and ready | `cross_dataset_experiment_design.md` |
| 4 | GUIOdyssey matched training | **Not started** | data files built and hashed; training and evaluation scripts compile; never run on a GPU |
| 5 | Paper positioning and schedule | Completed | `revised_hypotheses.md`, `revised_paper_positioning.md`, `revised_acl_proposal.md` |

## Why the GUIOdyssey training was not launched

The directive says to recommend a narrower contribution before spending substantial GPU time if the central novelty is already covered, and not to start an unplanned large grid. The audit reports that it is covered, and that the asymmetry a plain replication would show is already published for GUIOdyssey itself. A matched replication costs 31–36 GPU-hours and 9–11 hours of holder downtime. The experiments that decide whether the narrowed paper stands are cheaper and are on AndroidControl. So the choice of what to run next is yours.

## GPU jobs that ran

| Lease | Jobs | Generations | Holder downtime |
|---|---|---|---|
| `wronginstr-smoke-20261127` | 4 | 360 | 5 min 20 s |
| `wronginstr-full-20261127` | 9 | 14,490 | 81 min 16 s |

No training job ran. No other GPU use.

## Failed, partial or deferred

- Failed: none. One download session was killed by my own mistaken command and resumed without loss.
- Partial: none.
- Deferred: GUIOdyssey training and evaluation; the format-shift control; the dose-response runs; a second backbone (needs a model download that is not authorised).

## Not touched

Test data of either dataset; the sealed AndroidControl pilot; Label Studio and Projects 1–13; historical B1 artefacts; existing checkpoints and predictions (hashes re-checked after the run); the frozen `interventions.py` and `cross_eval.py`; the v3 controller and v4 adapter.

## Things I have not verified myself

- Every statement about prior work comes from the search agent. It says it read the central papers directly and that 58 neighbouring-field entries were read by helpers; it could not search OpenReview or Semantic Scholar. Several of the papers it cites are from 2026. They need to be opened and read before anything is cited or any claim is dropped on their account.
- How GUIOdyssey's step instructions were produced comes from a second agent's reading of that paper.
- Whether the base model saw GUIOdyssey or AndroidControl in pre-training.
