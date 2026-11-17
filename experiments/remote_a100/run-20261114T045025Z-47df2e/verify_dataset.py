from pathlib import Path
from collections import Counter
import shutil,sqlite3,json
from androidcontrol_annotation.io import Config,read_json,write_json,file_hash,now
from androidcontrol_annotation.workflow import load_checkpoint
from androidcontrol_annotation.service import native_tasks
from androidcontrol_annotation.pilot_review import fingerprint
from common import verify_seal,load_jsonl,object_hash
from runtime import load_inputs
from learning import learning_plan
out=Path(__file__).resolve().parent; cfg=Config('experiments/remote_a100/runtime/review/config.yaml')
assert (out/'finalization.exit').read_text().strip()=='0'
lines=(out/'logs/finalization.log').read_text().splitlines(); result=json.loads(next(line for line in reversed(lines) if line.startswith('{"run":')))
completed=Path(result['run']); receipt=read_json(completed/'human_review_receipt.json')
print(now(),'Stage 1: verify new checkpoint identity and official collector seals',flush=True)
cp,meta=load_checkpoint(cfg,receipt['checkpoint']); audit=verify_seal(completed/'audit'); dsseal=verify_seal(completed/'dataset')
summary=read_json(completed/'dataset_eligibility_summary.json'); manifest=read_json(completed/'dataset/dataset_manifest.json')
assert cp==Path(manifest['checkpoint_path']) and meta['checkpoint_id']==manifest['checkpoint_id']==summary['latest_canonical_checkpoint']['checkpoint_id']
assert meta['checkpoint_id']!=read_json(out/'frozen_checkpoint_verified.json')['id']
shutil.copytree(completed/'dataset',out/'dataset'); verify_seal(out/'dataset')
shutil.copy2(completed/'human_review_receipt.json',out/'human_review_receipt.json')
print(now(),'Stage 2: independently check inputs, screenshots, exclusions, and four-variant groups',flush=True)
groups=load_jsonl(out/'dataset/groups.evaluator_only.jsonl'); gt=load_jsonl(out/'dataset/ground_truth.evaluator_only.jsonl'); inputs=load_inputs(out/'dataset/model_inputs.jsonl',out/'dataset')
assert len(groups)==19 and len(inputs)==len(gt)==76
assert all(len(g['variants'])==4 for g in groups)
assert len({g['group_id'] for g in groups})==19
assert {r['example_id'] for r in inputs}=={r['example_id'] for r in gt}
expected={g['group_id']+':'+v['variant_id']:(g['image'],v['instruction']) for g in groups for v in g['variants']}
for row in inputs: assert (row['input']['raw_screenshot'],row['input']['current_instruction'])==expected[row['example_id']]
for g in groups: assert file_hash(out/'dataset'/g['image'])==g['image_sha256']
excluded=load_jsonl(completed/'audit/exclusions.jsonl'); assert len(excluded)==1 and excluded[0]['source_task_id']==2
assert excluded[0]['group_id'] not in {g['group_id'] for g in groups}
print(now(),'Stage 3: verify original reviews unchanged and assess episode-level split feasibility',flush=True)
snap=read_json(out/'private/project_snapshots.json'); unchanged={str(pid):{t['id']:fingerprint(t) for t in snap[str(pid)]}=={t['id']:fingerprint(t) for t in native_tasks(cfg,pid)} for pid in [1,5,6]}; assert all(unchanged.values())
backup=read_json(out/'database_backup.json')
with sqlite3.connect(Path(backup['source']).as_uri()+'?mode=ro',uri=True) as conn: integrity=conn.execute('PRAGMA integrity_check').fetchall()
assert integrity==[('ok',)] and file_hash(backup['backup'])==backup['backup_sha256']
plan=learning_plan(groups,experiment1_succeeded=False)
for split in plan['splits']:
    partitions=[set(split[k]) for k in ['train','validation','test']]
    assert all(not partitions[i]&partitions[j] for i in range(3) for j in range(i+1,3))
    for key in ['episode_id','image_sha256']:
        vals=[{g[key] for g in groups if g['group_id'] in ids} for ids in partitions]
        assert all(not vals[i]&vals[j] for i in range(3) for j in range(i+1,3))
write_json(out/'training_feasibility.json',plan,immutable=True)
evidence={'verified_at':now(),'official_output':str(completed),'checkpoint':str(cp),'checkpoint_id':meta['checkpoint_id'],'dataset_id':manifest['dataset_id'],'dataset_artifact_id':dsseal['artifact_id'],'audit_artifact_id':audit['artifact_id'],'approved_groups':len(groups),'instructions':len(inputs),'unique_episodes':len({g['episode_id'] for g in groups}),'unique_screenshots':len({g['image_sha256'] for g in groups}),'human_decisions':summary['human_review_decision_counts'],'excluded':excluded,'projects_unchanged':unchanged,'sqlite_integrity':integrity,'input_payload_keys':['raw_screenshot','current_instruction'],'model_receives_example_id':False,'training_executed':False}
write_json(out/'dataset_verification.json',evidence,immutable=True)
with (out/'annotation_finalization_report.md').open('x') as f:
    f.write(f'''# Human review finalized

Official finish_review.py exited 0 inside ac_prepare. All 20 human reviews are submitted by the original annotator as self_review. Decisions: **19 approved, 1 rejected (Task 2), 0 needs_review, 0 needs_context**. Source-version decisions, immutable source/review bindings, historical Project 5 resolution proofs and all 20 screenshot hashes verify. No human decision was changed.

New canonical checkpoint: `{cp}`  
Checkpoint ID: `{meta['checkpoint_id']}`.

The approved-only collector used this new checkpoint and retained 19 structurally valid groups / 76 instructions. Task 2 exclusion reasons are recorded verbatim in `dataset_verification.json`; its review_decision is rejected. Synthetic Projects 2 and 3 are excluded. Source drift for originals 4, 5, 6, 9, 13 remains explicitly bound to the reconciled historical/current versions; no source was overwritten.

Source/review content hashes and chosen source versions for every task are in `review_preflight.json`. The exact source bindings and review snapshots are in the new checkpoint. Official frozen audit: `{completed/'audit'}`. The audit and dataset seals were independently verified after collection, and the copied dataset under this run has the same seal.

Projects 1, 5, 6 retain identical stable annotation/task fingerprints before and after finalization. SQLite integrity is ok. Consistent backup: `{backup['backup']}`; SHA256 `{backup['backup_sha256']}`. The latest-checkpoint pointer and session finalization receipt were advanced by the official workflow; previous checkpoints and failed runs remain intact.
''')
with (out/'dataset_eligibility_report.md').open('x') as f:
    f.write(f'''# Approved evaluation dataset

19 approved groups, 76 instructions, {evidence['unique_episodes']} unique episodes and {evidence['unique_screenshots']} unique screenshots. Task 2 is rejected and absent. Canonical checkpoint `{meta['checkpoint_id']}`; dataset ID `{manifest['dataset_id']}`.

Artifacts in `dataset/`: `model_inputs.jsonl`, `groups.evaluator_only.jsonl`, `ground_truth.evaluator_only.jsonl`, `dataset_manifest.json`, content-addressed screenshot PNGs and `artifact_manifest.json`.

Every input payload contains exactly `raw_screenshot` and one `current_instruction`. The separate example_id is bookkeeping only: runtime.infer passes only image path and instruction into backend.predict. A/B identifiers, ground truth, targets, original goal/action, accessibility tree and other variants are not passed to the model. Evaluator labels remain in separate files. Native processor/model execution has not yet been smoke-tested.

All 19 exported image byte hashes verified; all 20 review source screenshots also verified. Dataset and audit seals pass. All four variants remain in one group; episode and exact-image overlap checks pass for each proposed split. Existing native input validation and the approved-only collector were reused, without an alternate approval mechanism.
''')
with (out/'training_status.md').open('x') as f:
    f.write('# Training not launched\n\n'+f"The canonical pilot has {len(groups)} groups from {evidence['unique_episodes']} episodes. The existing split feasibility planner was run for seeds 13, 37, 71 with episode and exact-image isolation. It does not train.\n\n"+'\n'.join(f"- Seed {s['seed']}: {s['status']}; independent components {s['independent_components']}; group counts {s['counts']}." for s in plan['splits'])+'\n\nThe four sampling strategies have equal example counts but their per-image exposures are not automatically matched; inspect training_feasibility.json. With only four unique variants per group, requiring quartet preservation and exact per-image exposure can make the arms identical. A nontrivial matched comparison is not yet established. Active token/optimizer budgets are unverified without the pinned processor. Do not launch this unmatched design or claim significance from this pilot. Zero-shot evaluation must complete, and user confirmation is required before any training.\n')
print(now(),'Verified 19 groups, 76 instructions, '+str(evidence['unique_episodes'])+' episodes; no training launched',flush=True)
