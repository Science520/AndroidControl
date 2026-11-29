# Minimal experiment plan and compute gate

29 November 2026. Complete the audits and reviewed data first. No full training matrix or model download is authorized.

## Stage 0: use existing evidence

Reuse archived mix50 and lowlevel predictions only for pilot variants whose source ID, screenshot, exact prompt, prediction hash and checkpoint adapter hash agree. Three seeds; screenshot-only, goal-only and goal+history conditions. This is a retrospective subset analysis, not new inference, not a fresh replication, and not evaluation of the new argument/history conflicts. Report episode-level intervals and the near-duplicate exposure of the original checkpoints. Cost: CPU only, zero GPU-hours. No new checkpoint outcomes enter H4 metric design.

## Stage 1: bounded diagnostic inference after semantic review

Select 40 independent reviewed validation episodes without using model success: 20 recoverable conflicts, 10 legitimate changes, 10 ambiguous/irrecoverable cases, if supply permits. No quota padding. Evaluate native, missing I, misleading I, and misleading I with independently sufficient fallback context on existing M and L at all three seeds (up to 960 generations). AndroidControl first; shared-action GUIOdyssey transfer separately, using a clearly disclosed schema adapter. No valid claim of second-dataset training replication from transfer alone.

Estimated 0.5–1.5 A100 GPU-hours including loading/CPU contention, based on Stage 3's approximately 0.94 seconds per generation plus measured shared-host overhead. Expected value: establishes whether recoverable, visually plausible conflicts persist beyond the old random mismatch benchmark. Stop early only for engineering failures, not favorable scores. Freeze the exact sample and prompt manifest before inference. No generation on unreviewed semantic labels is needed to decide whether the dataset is sound.

## Stage 2: smallest falsification training pilot, not launched

Only after review passes, compare five conditions on the same groups: ordinary SFT, random dropout, structured dropout, identical-data conflict-aware recovery SFT, and proposed sufficiency-conditioned consistency. Start with 500 updates / a matched 2,000 image-exposure budget per condition, one seed for engineering/falsification. Paired methods consume two exposures per group; equalize exposures and token/compute accounting, not merely updates. A strong same-data baseline and valid-change controls are mandatory.

Estimate 3–6 A100 GPU-hours for the five engineering runs, plus evaluation, based on scaling the earlier 2,000-update runs with initialization and contention allowance; measure before expanding. This stage is not confirmatory. A later three-seed extension would be approximately 9–18 GPU-hours plus evaluation, and must be separately justified. A full two-dataset/backbone matrix is not approved. Do not download another backbone without necessity, expected value and an explicit GPU-hour estimate.

## Review and stopping criteria

Data review fails if task-invalid alternatives cannot be distinguished from valid re-orderings, fallback sufficiency cannot be independently established, or duplicate quarantine leaves too few episode clusters. The present literal/history provenance conflicts alone do not pass. Method review fails if the proposal cannot beat identical-data SFT in principle, or ignores valid changed instructions by construction.

A method advances only if it improves reviewed recovery by at least 3 points, loses at most 2 points on native and legitimate-change cells, avoids increased inappropriate wait/refusal, and survives corruption-template holdout. These are pilot decision rules, not significance claims with one seed. Confirmatory runs require at least three seeds, locked data, and paired episode intervals. Report genuine online task success only if replay validates it; current data support offline step agreement.

## GPU policy

Use only `experiments/gui_factory/resource_manager/v5_selective/selective.py run --directory … SPEC.json`, followed by `verify`. Set max_parallel=1 initially and release the GPU immediately when no job is ready. The default v3 wrapper is forbidden for selective allocation. Keep unallocated ECHO holder workers running; never signal Pancancer or unrelated processes. No GPU was borrowed for Stage 4 audits or archived-prediction reuse. If v5 finds a foreign workload or cannot validate ownership/restoration, do not bypass it.
