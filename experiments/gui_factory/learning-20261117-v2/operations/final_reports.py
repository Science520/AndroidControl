import collections,json,pathlib,datetime
P=pathlib.Path(__file__).resolve().parents[1];R=P/'reports'
d=json.loads((P/'validation_analysis.json').read_text());f=json.loads((P/'selection/feasibility.json').read_text());b=d['selected'];initial=d['initial'];g=json.loads((P/'data/eligibility.json').read_text())
def append(name,text):
 with (R/name).open('a') as out:out.write('\n'+text+'\n')
append('baseline_training_report.md',f'''## Final observed validation interpretation

| Metric | Frozen base, new action prompt | B1 selected step64 |
|---|---:|---:|
| Token-weighted validation loss | {initial['loss']:.6f} | {b['best_validation_loss']:.6f} |
| Strict valid outputs | 6/32 | 32/32 |
| Correct action type | 2/32 | 20/32 |
| Action-type accuracy | 6.25% | 62.5% |
| Episode macro action-type accuracy | 6.86% | 61.81% |

The majority action **type-only** comparator obtains22/32=68.75%; it is not a complete action policy. B1 therefore does not beat this basic action-type comparator. Of22 gesture targets,19 predictions have the correct broad action type; their mean normalized touch/lift errors are0.4318/0.4872. Conditional coordinate metrics exclude the other3 gesture cases and must not be treated as overall grounding success. Text-input type accuracy is0/5, enter0/1, complete1/4. No type-correct text prediction exists, so a conditional text-exactness average is undefined, not successful.

Descriptive episode-cluster bootstrap action-type interval:48.39%–75.76% (five clusters,9999 percentile resamples). These are the same validation cases used for checkpoint selection, so the interval is not an unbiased final-test performance interval. No official test, sealed pilot, or online interaction evaluation occurred. Source high-level goals and screenshot-only inputs may have partial-observability ambiguity; that is a hypothesis for errors, not an adjudicated explanation.

Peak allocated GPU memory8,399,875,584 bytes (7.82GiB).64 updates,256 actual image exposures,248 distinct screenshots,102,723 nonpadding tokens and8,070 supervised tokens. Training-plus-final-evaluation elapsed145.28s excludes model loading, hashing and initial evaluation. All per-step timing, raw predictions, exposure records and checkpoint hashes are retained.

Conclusion: **reproducible bounded student training completed; learned action serialization; GUI policy quality insufficient.** No relational-utility superiority is established. Further development needs broader valid coverage and independently supported relational alternatives, not sealed-pilot tuning.
''')
append('training_pool_report.md',f'''## Actual coverage

The final478 training examples span53 episodes and12 observed activity packages;49 validation examples span5 episodes and3 packages. Training package counts:
```json
{json.dumps(d['apps_train'],indent=2)}
```
Validation package counts:
```json
{json.dumps(d['apps_validation'],indent=2)}
```
These are activity-package counts, not assumed application/task diversity. The source acquisition is AITW General only. The final eligible pool is far below the screenshot/example engineering targets after conservative quarantine. No additional source family was fabricated or called imported.
''')
(R/'selection_baseline_report.md').write_text(f'''# Selection baseline feasibility after B1

**Completed:** exact SciPy/HiGHS feasibility check with the actual B1 schedule; four solver contract tests pass. Reference schedule is feasible (status0). A distinct instruction selection with unchanged image/optimizer/token constraints is infeasible (status2).

Observed478 source rows,456 distinct screenshots,**zero screenshots with multiple distinct original instructions**. The actual B1 budget is256 examples,248 unique screenshots,102,723 actual nonpadding tokens,64 optimizer steps. The solver enforces each image slot, per-screenshot exposures, examples per update, tokens per update and total tokens. No approximate matching or relaxed fallback is used. See ../selection/feasibility.json and ../operations/selection_feasibility.py.

Seventeen screenshots have more than one raw source action under the same instruction. These are potential conflicts or harmless action variants, not independently established complementary decisions. Treating coordinate variation as a new valid intent would manufacture the required pool. Ten examples are queued for blind human review.

**Deferred:** B2 quality-filtered training, B3 embedding-diversity training, random/difficulty/pair-preserving/Weasel/relational controlled comparisons. Selector training experiments and gradient utility are not implemented or claimed completed. The generic feasibility solver accepts a finite external quality objective, but this is not a validated quality model or a completed B2 implementation. No B3 embedding acquisition/selection result is claimed for the new pool.

Required next pool: independently supported multiple instructions per screenshot, enough token-compatible alternatives to satisfy the same fixed quotas, and reviewed relations. Preserve duplicate-safe episode partitions and rerun feasibility before any comparison. A synthetic solver unit test is software validation only. Do not train redundant copies of identical effective data merely to occupy GPUs.
''')
append('gpu_lease_report.md','''## Executed controller versions

Smoke used controller v1. Training succeeded, but the first idle verification and EXIT check failed; the independent watchdog verified recovery at08:19:50Z. The failed telemetry sample was overwritten by v1 and is unavailable; exact cause is unproven. Exception logs are preserved. See execution_amendment_01_note.md.

B1 used versioned controller resource_manager/v2, with two consecutive idle samples, immutable per-attempt evidence and serialized/idempotent recovery. Seven controller tests pass. The model/data/prompt/training protocol hashes were unchanged. B1 verification observed0MiB with residual62% utilization immediately after exit, then two0MiB/0% samples, demonstrating why consecutive telemetry checks are useful. Final restoration was verified at08:27:25Z. No original workload was stopped or restarted.
''')
append('gpu_restoration_report.md','''## Final state

Both real CUDA runs ended with verified restoration receipts. Smoke verification was recovered by its independent watchdog; B1 normal release passed consecutive idle checks. All four visible devices are idle after completion. No original genuine workload was displaced. The fifth requested device remains unavailable to this environment. No dummy workload was created or restored. Busy-workload preemption remains deferred until a controller-specific checkpoint/resume adapter is independently verified.
''')
append('relational_utility_design.md','''## Measured feasibility result

The newly validated pool has456 distinct training screenshots and no distinct instruction alternatives per screenshot. Exact-budget MILP admits the B1 reference but no different instruction selection. Thus the requested fixed-exposure relational comparison is currently degenerate. B2/B3 and relational experiments are deferred; no utility weights were fitted, no per-example gradient utility was claimed, and no sealed/test outcome was consulted. The next annotation/source expansion must create an overcomplete valid instruction pool before selection training.
''')
(R/'annotation_queue_report.md').write_text('''# Asynchronous review

New Project9 contains10 blind visual-only tasks from eligible training-source episodes. No predictions, source actions, scores or prefilled approvals are shown to annotators. Source action disagreements are ranking evidence only, not adjudicated label errors. Project9 has zero annotations/predictions at import verification.

User-forwarded URL: http://127.0.0.1:8081/projects/9/data/ (local8081 forwarded to remote127.0.0.1:8080). Direct server URL: http://127.0.0.1:8080/projects/9/data/. The existing service was already running in ac_prepare:review_service; it was not restarted. The initial request to remote8081 failed and is retained in review_queue.log; the successful remote8080 import is separately recorded.

Draw a blue visual-target rectangle only if the exact goal and screenshot support a unique visible target. Otherwise choose needs_context or rejected and explain. Interaction remains not_testable and functional coverage not_assessed; no verified action region is implied. Approval is visual review only, not automatic permission to train. Existing Projects1–8,87 tasks,77 annotation objects,1 draft and25 predictions compare byte-for-byte at row level to the pre-import backup; only Project9 and its10 tasks were added.

Native submissions must be exported, source hashes/identity/timestamps checked, and reconciled into a NEW immutable checkpoint before any use. The current B1 dataset/checkpoints cannot be retroactively altered. Existing review_ingest.py supplies validation building blocks, but training admission still needs explicit review approval and versioning. No new human submission is assumed.
''')
(R/'REPORT.md').write_text(f'''# First real GUI student experiment — final status

**Completed:** bounded AITW acquisition (46 whole shards,1,154 complete source episodes,2,146,460,533 bytes); duplicate-safe eligibility (478 training examples/53 episodes,49 validation examples/5 episodes); Qwen3B LoRA smoke and64-update B1; exact budget feasibility audit; Project9 blind review queue; verified GPU restoration.

**Observed B1:**32/32 valid outputs,20/32 correct action type (62.5%), below68.75% majority-type comparator. Mean normalized touch error0.4318 on19 type-correct gesture predictions out of22 gesture cases. Validation loss1.3209→0.5735. These are validation observations from one seed, not benchmark test performance or functional success. Policy quality is insufficient for release.

**Failed/preserved:** first data round lacked validation coverage; initial smoke controller idle check failed and its failed telemetry sample is unavailable. Independent watchdog recovery succeeded. Controller-v2 fix and execution amendment are versioned; no model/prompt/data change accompanied the fix.

**Deferred:** busy-workload preemption without verified adapters; fifth GPU; large-scale training; B2/B3 and relational comparisons because no distinct instruction choices satisfy the fixed-image pool; Weasel reproduction; official-test and sealed-pilot evaluation. No training or mining of the remaining33 AndroidControl test observations, no pilot release, and no original annotation/target modification.

**Resources:** all four visible A100s restored idle. Original genuine workloads displaced:0. Persistent tmux queues/monitor and existing annotation service remain running; no GPU training job is left running or planned without a new gate.

Reports: [training pool](training_pool_report.md), [split integrity](split_integrity_report.md), [B1 results](baseline_training_report.md), [selection feasibility](selection_baseline_report.md), [relational design](relational_utility_design.md), [GPU leases](gpu_lease_report.md), [restoration](gpu_restoration_report.md), [annotation queue](annotation_queue_report.md), [acquisition audit](dataset_acquisition_audit.md). [Commands and recovery](../EXECUTION.md). Current artifact hashes: ../artifact_manifest.json; original dataset receipts: ../data/download_manifest.json; frozen training inputs: ../frozen_inputs.json.
''')
print('Final reports written from observed artifacts',flush=True)
