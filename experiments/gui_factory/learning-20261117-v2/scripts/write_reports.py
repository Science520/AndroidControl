"""Produce status reports from measured artifacts; never infer completed training."""
import json,pathlib,collections,datetime,hashlib,subprocess
P=pathlib.Path(__file__).resolve().parents[1];R=P/'reports';R.mkdir(exist_ok=True)
def read(name):
 p=P/name;return json.loads(p.read_text()) if p.exists() else None
def write(name,s):(R/name).write_text(s+'\n')
a=read('data/acquisition_summary.json');e=read('data/eligibility.json');smoke=read('runs/smoke/result.json');b=read('runs/b1/result.json');at=datetime.datetime.now(datetime.timezone.utc).isoformat()
write('training_pool_report.md',f'''# Training pool — {at}

Observed: {a['complete_source_episodes'] if a else 'pending'} complete AITW General episodes acquired, {a['download_bytes'] if a else 'pending'} source bytes. Only{len(read('data/download_manifest.json')['receipts']) if read('data/download_manifest.json') else 'pending'} of321 General shards were acquired; no full AITW dataset claim. The original engineering targets were500–1000 episodes,10,000–30,000 screenshots and20,000–50,000 examples; compare these with the measured eligible counts below, not with partial or quarantined records. Eligibility/quarantine reduces the usable pool further.

Final eligibility: {json.dumps(e,indent=2) if e else 'RUNNING; do not launch training yet.'}

PoolA is source human demonstrations, not new local human approval. PoolB independent grounding annotations remain reserved, and poolC teacher/Uni-GUI candidates remain excluded. All original instructions, raw actions, source RGB hashes, lossless PNG hashes, dimensions, app activities and episode IDs are retained. Raw complete shards remain archived with official checksums; source test contents are never model inputs. See dataset_acquisition_audit.md and ../data/download_manifest.json.
''')
write('split_integrity_report.md',f'''# Split integrity

State: {'PASSED' if e and e['passed'] else 'PENDING / BLOCKED'}.

Official AITW standard splits are unchanged. Complete episodes only; no step crosses a split and no transition crosses a gap. Whole episodes are quarantined for exact screenshot overlap, then for conservative perceptual overlap. Test use is limited to exclusion fingerprints, with no test actions/instructions exported into training manifests. No remaining AndroidControl official-test image is used for feature extraction, mining or development.

{json.dumps(e,indent=2) if e else 'Audit still running.'}

The near-duplicate heuristic does not prove semantic equivalence and cannot exhaustively detect all variants. Removing shared launcher/common UI states can bias the retained pool; report this selection effect. The independent grounding/pilot episodes remain reserved. Historical preservation: ../evidence/preservation_check.json. Source goals may require history beyond one screenshot; the baseline is offline next-action imitation, not verified online task success.
''')
write('baseline_training_report.md',f'''# B1 bounded behavior cloning

Smoke: {'COMPLETED' if smoke else 'NOT COMPLETED'}. B1: {'COMPLETED' if b else 'NOT COMPLETED'}.

Smoke result:
```json
{json.dumps(smoke,indent=2)}
```
B1 result:
```json
{json.dumps(b,indent=2)}
```

Protocol: ../protocol.md; exact code/input hashes: ../frozen_inputs.json. PEFT0.15.2 is installed separately from the historical inference environment. Qwen2.5-VL-3B revision66285546d2b821cf421d4f5eb2576359d3770cd3, LoRA8 q_proj/v_proj, one seed. B1 is a full execution of the declared64-update engineering budget if completed, not full-epoch, full-scale, or benchmark-complete training. Validation selects checkpoints; official test evaluation remains deferred to a final preregistered comparison.

Training logs count actual nonpadding tokens, supervised tokens, screenshot exposures, gradient norms, losses, elapsed step time and peak allocated memory. Raw predictions are retained. Invalid JSON is never repaired. Coordinate distances are conditional on valid gesture predictions and must be interpreted alongside invalid/action-type rates. No functional success or algorithmic superiority is established. Saved state includes adapter, optimizer, scheduler, Python/NumPy/Torch/CUDA RNG states and file hashes. Resume is supported by train_bc.py --resume CHECKPOINT with a new verified lease; see execution commands.
''')
leases=[]
for p in sorted((P/'leases').glob('*/lease.json')):
 d=p.parent;m=json.loads(p.read_text());rr=json.loads((d/'restoration_report.json').read_text()) if (d/'restoration_report.json').exists() else None
 leases.append({'directory':d.name,'gpu_uuid':m['gpu_uuid'],'original_workloads':len(m['original_workloads']),'restoration_verified':rr['verified'] if rr else None,'purpose':'lifecycle CPU contract test' if 'contract' in d.name else 'real GPU experiment'})
write('gpu_lease_report.md',f'''# GPU leases

Implemented and tested: idle-resource snapshots, shared factory locks, immutable lease, UUID selection, PID+start-time+boot-ID checks, registered-child launch, EXIT trap and separate restoration watchdog. Four A100s visible; fifth unavailable. No original workload needed suspension. Genuine Pancancer jobs were not changed. Artificial holders previously stopped are not restarted.

NOT implemented for execution: generic busy-job checkpoint/preemption/restoration. This is blocked until workload-specific controller/checkpoint adapters can prove optimizer/scheduler/RNG recovery and actual resumed progress. Unknown checkpoint metadata is never invented. User authorization to suspend does not make an unknown checkpoint resumable.

Private snapshots under ../leases are mode-restricted and may contain process environments; do not publish. Resource estimates are<=24GiB/1hour per training attempt. GPU utilization history continues in ../../logs via the existing monitor.

{json.dumps(leases,indent=2)}
''')
write('gpu_restoration_report.md',f'''# Resource restoration

{json.dumps(leases,indent=2)}

A null verification means still running or not yet verified; it is not success. A true value confirms the leased UUID has no compute process,<=64MiB used memory and0% utilization. Since original workload lists were empty, no original launch/checkpoint was restored, and no training-progress restoration claim is made. Lifecycle success and abrupt-owner-death tests passed using CPU children. Real CUDA attempts have separate reports. Recovery is idempotent and refuses a live owner, PID reuse or unknown process.
''')
write('REPORT.md',f'''# GUI learning run — {at}

- Data acquisition: {'COMPLETED' if a else 'RUNNING'}.
- Data/split gate: {'PASSED' if e and e['passed'] else 'PENDING / BLOCKED'}.
- Student smoke: {'COMPLETED' if smoke else 'NOT COMPLETED'}.
- B1 bounded64-update run: {'COMPLETED' if b else 'NOT COMPLETED'}.
- B2/B3 and relational controlled comparisons: not yet completed; no superiority claim.
- Sealed pilot and independent grounding sets: preserved, not evaluated or trained on.
- Busy-workload preemption: deferred pending validated workload-specific adapters; current idle lease is sufficient for this run.

Reports: [pool](training_pool_report.md), [split integrity](split_integrity_report.md), [B1](baseline_training_report.md), [lease](gpu_lease_report.md), [restoration](gpu_restoration_report.md), [dataset audit](dataset_acquisition_audit.md). See ../EXECUTION.md for exact status, attach and recovery commands. Historical factory release remains unchanged.
''')
print('Reports refreshed from observed files at',at,flush=True)
