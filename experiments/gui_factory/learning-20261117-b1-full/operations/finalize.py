import json,pathlib,hashlib,datetime,collections,subprocess,shutil
P=pathlib.Path(__file__).resolve().parents[1];ROOT=P.parents[2];R=P/'reports'
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def log(s):print(datetime.datetime.now(datetime.timezone.utc).isoformat(),s,flush=True)
log('1/5 verify completed full budget and input identities')
b=json.loads((P/'runs/b1/result.json').read_text());assert b['completed'] and b['optimizer_steps']==359 and b['image_exposures']==1434
for n,h in json.loads((P/'frozen_inputs.json').read_text())['files'].items():assert sha(P.parent/n)==h,n
assert json.loads((P/'leases/b1-full-v3/restoration_report.json').read_text())['verified']
log('2/5 load descriptive validation and feasibility analyses')
d=json.loads((P/'validation_analysis.json').read_text());f=json.loads((P/'selection/feasibility.json').read_text());assert f['distinct_selection_feasibility']['status']==2
check=json.loads((P/'release/checkpoint_verification.json').read_text());assert len(check)==3
initial=d['initial'];interval=d['episode_cluster_bootstrap_action_type_95_interval'];metrics=b['validation_metrics']
log('3/5 write outcome reports; preserve previous reports')
(R/'baseline_training_report.md').write_text(f'''# B1 full three-pass baseline

COMPLETED:359 optimizer updates,1,434 image exposures, every478 source example exactly three times. The final update has2 examples; no extra repeat was introduced. Nonpadding tokens:{b['nonpadding_tokens']}; supervised tokens:{b['supervised_tokens']}. Peak GPU allocated memory:{b['peak_gpu_memory_bytes']} bytes. Training plus final evaluation elapsed:{b['elapsed_training_and_final_eval_seconds']:.2f}s (excludes hashing, loading and initial loss).

This budget was registered as protocolv3 after the separate64-update engineering run. It is an explicit development-budget revision, not a fixed-budget algorithm comparison. Same data, prompt, source actions, processor, model revision and LoRA setup; fresh initialization. Initial frozen-base generation reused with its SHA provenance, not regenerated. Initial loss recomputed. Checkpoint selection at120/240/359 by lowest token-weighted validation loss. Selected checkpoint:{pathlib.Path(b['selected_checkpoint']).name}.

| Validation metric | Frozen base | Full B1 |
|---|---:|---:|
| Loss | {initial['loss']:.6f} | {b['best_validation_loss']:.6f} |
| Invalid outputs | {initial['generation']['invalid_rate']:.2%} | {metrics['invalid_rate']:.2%} |
| Action-type accuracy | {initial['generation']['action_type_accuracy']:.2%} | {metrics['action_type_accuracy']:.2%} |
| Episode macro action-type accuracy | {initial['generation']['episode_macro_action_type_accuracy']:.2%} | {metrics['episode_macro_action_type_accuracy']:.2%} |

32 validation examples/five episodes, also used for checkpoint selection. Majority action-type comparator:{d['majority_type_only_validation_accuracy']:.2%}; it is not a complete action policy. Mean normalized touch error:{metrics['conditional_mean_touch_distance']}; mean lift error:{d['mean_lift_distance_conditional']}, conditional on{d['gesture_coordinate_denominator']} valid gesture predictions among{d['ground_truth_gestures']} gesture targets. Invalid or other-action predictions are not counted as grounding successes. No approved target rectangles or functional regions exist for these source action metrics.

Descriptive episode-cluster bootstrap action-type interval:{interval[0]:.2%}–{interval[1]:.2%};9999 percentile resamples. Only five clusters and repeated use of this development subset limit interpretation; this is not an unbiased final-test interval. Per-action and per-episode results are preserved in ../validation_analysis.json. No official-test, online task-success or sealed-pilot evaluation. No relational algorithm superiority is claimed.

All three checkpoints were hash-verified and CPU-loaded, including optimizer/scheduler and Python/NumPy/Torch/CUDA RNG states. The earlier64-update run and all historical metrics remain immutable. Differences between these training budgets are descriptive learning behavior, not an equal-budget comparison. Any future B2/B3 run must use a newly feasible pool and exactly matched budgets, not be compared casually to these runs.
''')
for name,old in [('training_pool_report.md','training_pool_report.md'),('split_integrity_report.md','split_integrity_report.md'),('relational_utility_design.md','relational_utility_design.md')]:
 (R/name).write_text(f'# Unchanged source protocol and evidence\n\nSee [sealed source report](../../learning-20261117-v2/reports/{old}). The full-pass run uses the exact same eligible train/validation manifests; SHA identities are checked in ../frozen_inputs.json. No new source records, test/pilot labels or human approvals were introduced.\n')
(R/'selection_baseline_report.md').write_text(f'''# Exact selection feasibility at the full B1 budget

Reference schedule feasible; a distinct instruction selection remains infeasible (HiGHS status2).478 source records/456 screenshots;0 screenshots with multiple distinct original instructions. Actual reference:{b['image_exposures']} examples,{b['nonpadding_tokens']} nonpadding tokens,359 updates; every source record three times, with per-screenshot exposure and per-update token equality. See ../selection/feasibility.json.

B2/B3 and relational controlled comparisons remain DEFERRED. Different raw source gestures under the same instruction are not automatically valid alternative intents. No embedding similarity is treated as equivalence. Build an independently supported overcomplete instruction pool, then solve feasibility again before training. No Weasel/gradient-utility result is fabricated. Existing [Project9 queue](http://127.0.0.1:8081/projects/9/data/) supports source-conflict review, not automatic approval or training admission.
''')
lease=json.loads((P/'leases/b1-full-v3/lease.json').read_text());restore=json.loads((P/'leases/b1-full-v3/restoration_report.json').read_text())
(R/'gpu_lease_report.md').write_text(f'''# Full-run GPU lease

Controller v2, immutable lease{lease['lease_id']}, UUID{lease['gpu_uuid']}. Owner and child PID/start-time/boot-ID, private original snapshot, runtime code SHA and actual exit status are preserved under ../leases/b1-full-v3. Fresh allocation was idle; original workloads displaced:0. Estimated<=24GiB/1hour; observed peak{b['peak_gpu_memory_bytes']} bytes. No original genuine workload or Pancancer job was stopped. Four devices visible, fifth unavailable.

EXIT trap plus independent watchdog; consecutive idle verification, immutable per-attempt samples and serialized idempotent recovery. Busy preemption is still unavailable without a verified workload-specific checkpoint/controller adapter. The initial smoke controller-v1 failure and successful independent recovery remain in the prior sealed report; they were not erased.
''')
(R/'gpu_restoration_report.md').write_text(f'''# Verified full-run restoration

Verified:{restore['verified']} at{restore['at']}. No compute contexts on the leased UUID,<=64MiB and0% utilization in two consecutive samples. Own child exited; no original workload required restart and no dummy holder was launched. Full observations are in ../leases/b1-full-v3/restoration_report.json. Persistent remote workers remain ready; no GPU job is automatically scheduled after this completed baseline.
''')
(R/'REPORT.md').write_text(f'''# First complete bounded GUI Agent baseline

**COMPLETED:** three full passes over478 independently sourced training examples/53 episodes,359 optimizer updates,1,434 image exposures,{b['nonpadding_tokens']} nonpadding tokens. Same frozen49-example/five-episode validation pool;32-case scoring subset. Original Qwen2.5-VL-3B revision66285546d2b821cf421d4f5eb2576359d3770cd3 plus LoRA. All earlier evidence and the64-update engineering run are immutable.

**Observed validation:** strict validity{1-metrics['invalid_rate']:.2%}; action-type accuracy{metrics['action_type_accuracy']:.2%} versus{d['majority_type_only_validation_accuracy']:.2%} majority-type comparator; conditional touch error{metrics['conditional_mean_touch_distance']}. One seed, five clusters, no functional-success or final-test claim. These development observations do not authorize the sealed pilot or establish relational utility.

**DEFERRED:** B2/B3 and relational comparisons because fixed screenshot quotas offer no distinct verified instruction alternatives; busy-workload preemption without verified adapters; fifth GPU; official-test/19-group pilot evaluation. No test observations or teacher candidates entered training.

**Resources/review:** full-run restoration verified; existing genuine jobs unchanged. Ten blind visual-only tasks remain in [Project9](http://127.0.0.1:8081/projects/9/data/), with original Projects1–8 untouched. See [execution commands](../EXECUTION.md).

Reports: [pool](training_pool_report.md), [split integrity](split_integrity_report.md), [B1 results](baseline_training_report.md), [selection](selection_baseline_report.md), [relational design](relational_utility_design.md), [lease](gpu_lease_report.md), [restoration](gpu_restoration_report.md). Source acquisition/QA and the failed first round are linked through the [sealed engineering release](../../learning-20261117-v2/reports/REPORT.md).
''')
log('4/5 snapshot runtime history and seal artifact identities')
(P/'release/gpu_final.csv').write_text(subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv'],text=True))
shutil.copyfile(P.parent/'job_status.json',P/'release/job_status_snapshot.json')
files=[]
for p in sorted(P.rglob('*')):
 if p.is_file() and '__pycache__' not in p.parts and p.name!='artifact_manifest.json':files.append({'path':str(p.relative_to(P)),'bytes':p.stat().st_size,'sha256':sha(p)})
m={'kind':'three-pass-b1-v3','created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':files};m['manifest_id']=hashlib.sha256(json.dumps(m,sort_keys=True).encode()).hexdigest();save(P/'artifact_manifest.json',m)
for p in P.rglob('*'):
 if p.is_file() and '__pycache__' not in p.parts:p.chmod(0o400 if '/leases/' in str(p) else 0o444)
log('5/5 full baseline release sealed '+m['manifest_id'])
