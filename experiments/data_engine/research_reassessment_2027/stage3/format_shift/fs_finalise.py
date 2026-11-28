"""After a format-shift run: confirm checkpoints unchanged, add predicted-action shares and the label x content table, write MANIFEST.json. usage: fs_finalise.py RUN_ID"""
import collections, glob, hashlib, json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parents[1]; X = RR / 'cross_condition'; RUN = HERE / 'runs' / sys.argv[1]
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
R = json.loads((RUN / 'results.json').read_text()); SEEDS = [20261125, 20261126, 20261127]
# 1. checkpoints byte-identical to the phase-0 audit
audit = json.loads((X / 'audit_phase0.json').read_text())['checkpoints']; ck = {}
for name, a in audit.items():
    d = RR / 'lora/runs' / name / 'checkpoint-02000'
    if not d.exists(): continue
    f = d / 'adapter_model.safetensors'; rec = json.dumps(a); ck[name] = sha(f) in rec
R['checkpoints_unchanged_vs_phase0_audit'] = {'checked': len(ck), 'all_match': all(ck.values())}
# 2. predicted action-type shares, native versus each format cell (3 seeds pooled)
def rows(c, cell, s):
    p = RUN / 'predictions' / f'{c}_seed{s}' / cell / 'validation.jsonl'
    if not p.exists(): p = X / 'predictions' / f'{c}_seed{s}' / cell / 'validation.jsonl'
    if not p.exists(): p = RR / 'lora/runs' / f'{c}_seed{s}' / 'predictions_validation.jsonl'
    return [json.loads(l) for l in open(p)]
def ptype(r): return r.get('pred_type') or ((r.get('parsed') or r.get('prediction') or {}).get('action') if isinstance(r.get('parsed') or r.get('prediction'), dict) else None) or 'INVALID'
shares = {}; first = {}
for m, c, native, cells in (('C', 'step', 'I3', ['C_rename', 'C_reorder', 'C_altfield']), ('B', 'goal_history', 'I2', ['B_rename', 'B_reorder', 'B_altfield'])):
    for cell in [native] + cells:
        cnt = collections.Counter(); f0 = collections.Counter(); n0 = 0
        for s in SEEDS:
            for r in rows(c, cell, s):
                cnt[ptype(r)] += 1
                if r['source_id'].endswith(':0'): f0[ptype(r)] += 1; n0 += 1
        shares[f'{m}/{cell}'] = {a: round(100 * n / sum(cnt.values()), 1) for a, n in cnt.most_common()}
        first[f'{m}/{cell}'] = {a: round(100 * n / n0, 1) for a, n in f0.most_common()}
R['predicted_action_share'] = shares; R['predicted_action_share_first_step_of_episode'] = first
# 3. label x content for C and B (earlier cells read from the cross-condition run)
def acc(c, cell): return round(100 * float(np.mean([[float(r['step_correct']) for r in rows(c, cell, s)] for s in SEEDS])), 1)
R['label_by_content'] = {'C': {'label Instruction, content step instruction (native)': acc('step', 'I3'), 'label Goal, content step instruction': acc('step', 'C_altfield'), 'label Task, content step instruction': acc('step', 'C_rename'),
                               'label Instruction, content goal': acc('step', 'I1_Cs'), 'label Goal, content goal': acc('step', 'I1')},
                         'B': {'label Goal, content goal (+history, native)': acc('goal_history', 'I2'), 'label Instruction, content goal (+history)': acc('goal_history', 'B_altfield'), 'label Task, content goal (+history)': acc('goal_history', 'B_rename'),
                               'label Instruction, content step instruction (no history)': acc('goal_history', 'I3')}}
(RUN / 'results.json').write_text(json.dumps(R, indent=1, ensure_ascii=False))
files = sorted(p for p in RUN.rglob('*') if p.is_file() and p.name != 'MANIFEST.json'); plan = json.loads((RUN / 'plan.json').read_text())
man = {'run_id': RUN.name, 'protocol_version': 'fs-v1', 'plan': {k: v for k, v in plan.items() if k != 'jobs'}, 'code_sha256': {f: sha(HERE / f) for f in ('fs_interventions.py', 'fs_eval.py', 'fs_analyse.py', 'fs_finalise.py', 'build_fs_plans.py')},
       'inputs': {'validation_data_sha256': sha(RR / 'lora/data/eval_validation.jsonl'), 'interventions_sha256': sha(X / 'interventions.py')}, 'files': {str(p.relative_to(RUN)): {'sha256': sha(p), 'bytes': p.stat().st_size} for p in files}}
(RUN / 'MANIFEST.json').write_text(json.dumps(man, indent=1))
print(json.dumps({k: R[k] for k in ('checkpoints_unchanged_vs_phase0_audit', 'label_by_content')}, indent=1)); print(json.dumps(shares)); print(json.dumps(first)); print('files in manifest', len(files))
