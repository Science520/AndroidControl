"""Gates and analysis for a format-shift run (CPU). usage: fs_analyse.py RUN_ID   writes runs/RUN_ID/run_check.json and results.json"""
import hashlib, json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parents[1]; X = RR / 'cross_condition'; sys.path.insert(0, str(HERE)); import fs_interventions as F
RUN = HERE / 'runs' / sys.argv[1]; plan = json.loads((RUN / 'plan.json').read_text()); sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest(); SEEDS = [20261125, 20261126, 20261127]
val = [json.loads(l) for l in (RR / 'lora/data/eval_validation.jsonl').read_text().splitlines()]; BY = {r['source_id']: r for r in val}; ids = [r['source_id'] for r in val]
if plan.get('limit_ids'): ids = json.loads((X / plan['limit_ids']).read_text())[:plan.get('first') or None]
pct = lambda x: round(100 * float(x), 1); jl = lambda p: [json.loads(l) for l in pathlib.Path(p).read_text().splitlines()]
chk = {'cells': {}, 'problems': [], 'frozen_files_match': all(sha(HERE / f) == v for f, v in plan['frozen_sha256'].items())}
for name, job in plan['jobs'].items():
    cp = RR / 'lora/runs' / job['checkpoint'] / 'checkpoint-02000'
    for cell in job['cells']:
        d = RUN / 'predictions' / job['checkpoint'] / cell; key = f"{job['checkpoint']}/{cell}"
        if not (d / 'validation.meta.json').exists(): chk['problems'].append('missing ' + key); continue
        P = jl(d / 'validation.jsonl'); m = json.loads((d / 'validation.meta.json').read_text())
        c = {'rows_and_order': [p['source_id'] for p in P] == ids, 'file_hash': sha(d / 'validation.jsonl') == m['predictions_sha256'], 'adapter_hash': m['adapter_sha256'] == sha(cp / 'adapter_model.safetensors'),
             'prompt_equals_spec': all(p['user_text'] == F.user_text(BY[p['source_id']], cell) for p in P), 'same_information_as_native': all(F.same_information(BY[p['source_id']], cell) for p in P),
             'no_target_in_prompt': all(F.IV.dumps(BY[p['source_id']]['target']) not in p['user_text'] or BY[p['source_id']]['target'] in BY[p['source_id']]['history'] for p in P), 'code_hashes': m['frozen_sha256'] == plan['frozen_sha256'], 'no_partial': not (d / 'validation.jsonl.partial').exists()}
        chk['cells'][key] = {'n': len(P), 'invalid': sum(not p['valid'] for p in P), 'step_accuracy': pct(m['metrics']['step_accuracy']), 'generate_seconds_mean': m['generate_seconds_mean'], 'checks': c, 'example': {'prompt': P[0]['user_text'][:160], 'raw_output': P[0]['raw_output'][:80]}}
        if not all(c.values()): chk['problems'].append(f'{key}: {[k for k, v in c.items() if not v]}')
tot = sum(c['n'] for c in chk['cells'].values()); chk['summary'] = {'cells_expected': sum(len(j['cells']) for j in plan['jobs'].values()), 'cells_passing': sum(all(c['checks'].values()) for c in chk['cells'].values()), 'generations': tot, 'invalid_outputs': sum(c['invalid'] for c in chk['cells'].values()),
                                                                 'problems': len(chk['problems']), 'frozen_files_match': chk['frozen_files_match'], 'generate_seconds_per_example': round(sum(c['n'] * c['generate_seconds_mean'] for c in chk['cells'].values()) / max(tot, 1), 3)}
(RUN / 'run_check.json').write_text(json.dumps(chk, indent=1, ensure_ascii=False)); print(json.dumps(chk['summary'])); print(chk['problems'][:6])
if plan.get('limit_ids'):
    for k, c in chk['cells'].items(): print(k, c['n'], c['invalid'], c['step_accuracy'], json.dumps(c['example'], ensure_ascii=False)[:230])
    sys.exit(0)
# ---------------- analysis (full runs only) ----------------
eps = np.array([r['episode_id'] for r in val]); ty = np.array([r['target']['action'] for r in val]); NAT = {'step': 'I3', 'goal_history': 'I2'}; NAME = {'step': 'C', 'goal_history': 'B'}
def boot(v, mask=None):
    v = np.asarray(v, float); m = np.ones(len(v), bool) if mask is None else mask; v = v[m]; e = eps[m]; u, inv = np.unique(e, return_inverse=True); s = np.bincount(inv, v, len(u)); c = np.bincount(inv, minlength=len(u))
    b = np.random.default_rng(0).integers(0, len(u), (4000, len(u))); x = s[b].sum(1) / np.maximum(c[b].sum(1), 1); return [pct(v.mean()), pct(np.quantile(x, .025)), pct(np.quantile(x, .975))]
def arr(c, cell, key='step_correct'):
    o = []
    for s in SEEDS:
        for p in (RUN / 'predictions' / f'{c}_seed{s}' / cell / 'validation.jsonl', X / 'predictions' / f'{c}_seed{s}' / cell / 'validation.jsonl', RR / 'lora/runs' / f'{c}_seed{s}' / 'predictions_validation.jsonl'):
            if p.exists(): o.append([float(x[key]) for x in jl(p)]); break
    return np.array(o)
out = {'run': RUN.name, 'models': {}}
for c, fs_cells, removal in (('step', ['C_rename', 'C_reorder', 'C_altfield'], {'information removed, native layout (Instruction: none)': 'I0_Cm', 'field deleted': 'I0'}),
                             ('goal_history', ['B_rename', 'B_reorder', 'B_altfield'], {'information removed, native layout (goal and history: none)': 'I0_Bm', 'history only removed, native layout': 'I1_Bm', 'both fields deleted': 'I0', 'history field deleted': 'I1'})):
    nat = arr(c, NAT[c]); o = {'native': {'step_accuracy': boot(nat.mean(0)), 'per_seed': [pct(x.mean()) for x in nat]}, 'format_shift': {}, 'information_removal': {}}
    for cell in fs_cells:
        a = arr(c, cell); d = nat - a; ok = nat == 1
        o['format_shift'][cell] = {'description': F.CELLS[cell][3], 'step_accuracy': boot(a.mean(0)), 'per_seed': [pct(x.mean()) for x in a], 'loss_vs_native': boot(d.mean(0)), 'loss_per_seed': [pct(x.mean()) for x in d], 'type_accuracy': pct(arr(c, cell, 'type_correct').mean()),
                                   'invalid_outputs': int((arr(c, cell, 'valid') == 0).sum()), 'by_action_loss': {t: {'n': int((ty == t).sum()), 'loss': boot(d.mean(0), ty == t)} for t in ('click', 'scroll', 'wait', 'type', 'open_app') },
                                   'originally_correct_still_correct_pct': pct((a * ok).sum() / ok.sum()), 'originally_wrong_now_correct_pct': pct((a * (nat == 0)).sum() / (nat == 0).sum()), 'outputs_identical_to_native_pct': None}
    for lab, cell in removal.items():
        a = arr(c, cell); d = nat - a; o['information_removal'][lab] = {'cell': cell, 'step_accuracy': pct(a.mean()), 'loss_vs_native': boot(d.mean(0)), 'loss_per_seed': [pct(x.mean()) for x in d]}
    worst = max(o['format_shift'], key=lambda k: o['format_shift'][k]['loss_vs_native'][0]); info = list(o['information_removal'].values())[0]['loss_vs_native'][0]
    o['decision'] = {'largest_format_shift_loss': {worst: o['format_shift'][worst]['loss_vs_native']}, 'missing_information_loss_native_layout': info, 'ratio_format_to_information': round(o['format_shift'][worst]['loss_vs_native'][0] / info, 3),
                     'negligible (upper bound of every format loss below 5 points)': all(v['loss_vs_native'][2] < 5 for v in o['format_shift'].values()), 'separable (largest format loss below a quarter of the information loss)': o['format_shift'][worst]['loss_vs_native'][0] < 0.25 * info,
                     'any_format_loss_of_10_points_or_more': any(v['loss_vs_native'][0] >= 10 for v in o['format_shift'].values())}
    out['models'][NAME[c]] = o
(RUN / 'results.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
for m, o in out['models'].items():
    print('\n##', m, 'native', o['native'])
    for k, v in o['format_shift'].items(): print('  ', k, 'acc', v['step_accuracy'], 'loss', v['loss_vs_native'], v['loss_per_seed'], 'invalid', v['invalid_outputs'], 'kept', v['originally_correct_still_correct_pct'], 'gained', v['originally_wrong_now_correct_pct'], {t: x['loss'][0] for t, x in v['by_action_loss'].items()})
    for k, v in o['information_removal'].items(): print('  ', k, v['step_accuracy'], v['loss_vs_native'])
    print('  ', o['decision'])
