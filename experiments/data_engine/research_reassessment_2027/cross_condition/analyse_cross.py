"""Cross-condition analysis (CPU, read-only on predictions). usage: analyse_cross.py [PRED_ROOT=predictions] [OUT_PREFIX=cross_condition_results]
Seeds are never pooled as episodes: per-step scores are averaged over seeds, then episodes are resampled."""
import collections, csv, json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parent; sys.path.insert(0, str(RR / 'lora')); sys.path.insert(0, str(HERE))
import train_masked as T  # noqa: E402  (summarise = the training-time metric code)
PRED = HERE / (sys.argv[1] if len(sys.argv) > 1 else 'predictions'); OUT = sys.argv[2] if len(sys.argv) > 2 else 'cross_condition_results'
SEEDS = [20261125, 20261126, 20261127]; COND = {'A': 'screen', 'B': 'goal_history', 'C': 'step'}; NATIVE = {'A': 'I0', 'B': 'I2', 'C': 'I3'}
ROLE = {('A', 'I0'): 'native', ('A', 'I1'): 'OOD', ('A', 'I2'): 'OOD', ('A', 'I3'): 'OOD', ('B', 'I2'): 'native', ('B', 'I0_Bm'): 'ablation, marker (primary)', ('B', 'I1_Bm'): 'ablation, marker (primary)',
        ('B', 'I0'): 'ablation, field removed (robustness)', ('B', 'I1'): 'ablation, field removed (robustness)', ('B', 'IH_Bm'): 'ablation, marker (exploratory)', ('B', 'I3'): 'OOD', ('C', 'I3'): 'native',
        ('C', 'I0_Cm'): 'ablation, marker (primary)', ('C', 'I0'): 'ablation, field removed (robustness)', ('C', 'I2'): 'substitution', ('C', 'I1'): 'substitution', ('C', 'I1_Cs'): 'substitution, slot (robustness)',
        ('A', 'I0_swap'): 'image-swap control (exploratory)', ('B', 'I2_swap'): 'image-swap control (exploratory)', ('C', 'I3_swap'): 'image-swap control (exploratory)'}
ACTIONS = ['click', 'scroll', 'wait', 'type', 'open_app', 'back', 'long_press']; CELLS = ['screen_alone', 'needs_goal', 'needs_history_given_goal', 'needs_step_instruction', 'unresolved_by_probe']
DATA = {ev: [json.loads(l) for l in (RR / 'lora/data' / fn).read_text().splitlines()] for ev, fn in (('validation', 'eval_validation.jsonl'), ('probe_labelled', 'eval_probe_labelled.jsonl'))}
META = {ev: {r['source_id']: r for r in rows} for ev, rows in DATA.items()}
r4 = lambda x: None if x is None else round(float(x), 4); pct = lambda x: None if x is None else round(100 * float(x), 1)


def boot(v, eps, n=4000, seed=0):
    v = np.asarray(v, float); u, inv = np.unique(np.asarray(eps), return_inverse=True); s = np.bincount(inv, v, len(u)); c = np.bincount(inv, minlength=len(u))
    b = np.random.default_rng(seed).integers(0, len(u), (n, len(u))); m = s[b].sum(1) / c[b].sum(1)
    return [pct(v.mean()), pct(np.quantile(m, .025)), pct(np.quantile(m, .975))]


def load(m, s, iid, ev):
    """returns (rows, source) or None. New-pipeline predictions take precedence; stored training-time predictions are used for native cells otherwise."""
    p = PRED / f'{COND[m]}_seed{s}' / iid / f'{ev}.jsonl'
    if p.exists() and (p.parent / f'{ev}.meta.json').exists(): return [json.loads(l) for l in p.read_text().splitlines()], 'new'
    if iid == NATIVE[m] and PRED.name == 'predictions': return [json.loads(l) for l in (RR / 'lora/runs' / f'{COND[m]}_seed{s}' / f'predictions_{ev}.jsonl').read_text().splitlines()], 'reused'
    return None


cells = {}  # (m, iid, ev) -> {'seeds': [...], 'ids': [...], 'eps': [...], 'step': S x N, 'type': S x N, 'valid': S x N, 'rows': {seed: rows}, 'source': ...}
iids = sorted({iid for (m, iid) in ROLE})
for (m, iid) in ROLE:
    for ev in DATA:
        got = {s: load(m, s, iid, ev) for s in SEEDS}; got = {s: g for s, g in got.items() if g}
        if not got: continue
        common = set.intersection(*[{x['source_id'] for x in g[0]} for g in got.values()]); ids = [r['source_id'] for r in DATA[ev] if r['source_id'] in common]
        by = {s: {x['source_id']: x for x in g[0]} for s, g in got.items()}
        cells[(m, iid, ev)] = {'seeds': sorted(got), 'ids': ids, 'eps': [META[ev][i]['episode_id'] for i in ids], 'rows': {s: [by[s][i] for i in ids] for s in got}, 'source': sorted({g[1] for g in got.values()}),
                               **{k: np.array([[float(by[s][i][f]) for i in ids] for s in sorted(got)]) for k, f in (('step', 'step_correct'), ('type', 'type_correct'), ('valid', 'valid'))}}
out = {'pred_root': PRED.name, 'cells': {}, 'contrasts': {}, 'recovery': {}, 'per_action': {}, 'per_action_contrasts': {}, 'probe_cells': {}, 'episode_level': {}, 'seed_interaction': {}, 'native_regeneration_check': {}, 'priors': {}, 'notes': {}}
csv_rows = []
for (m, iid, ev), c in sorted(cells.items()):
    per = {}
    for s in c['seeds']:
        sm = T.summarise(c['rows'][s]); mp = PRED / f'{COND[m]}_seed{s}' / iid / f'{ev}.meta.json'; meta = json.loads(mp.read_text()) if mp.exists() and 'new' in c['source'] else None
        if meta: lat, mem = meta['generate_seconds_mean'], meta['peak_gpu_memory_bytes'] / 2**30
        else:
            res = json.loads((RR / 'lora/runs' / f'{COND[m]}_seed{s}' / 'result.json').read_text()); lat, mem = res['metrics'][ev]['generation_seconds'] / res['metrics'][ev]['n'], res['peak_gpu_memory_bytes'] / 2**30
        per[s] = {'n': sm['n'], 'step_accuracy': pct(sm['step_accuracy']), 'action_type_accuracy': pct(sm['action_type_accuracy']), 'balanced_accuracy': pct(sm['balanced_accuracy']), 'macro_f1': pct(sm['macro_f1']), 'strict_validity': pct(sm['strict_validity']),
                  'invalid_outputs': int(sum(not x['valid'] for x in c['rows'][s])), 'episode_macro_step_accuracy': pct(sm['episode_macro_step_accuracy']), 'pointer_error_median': r4(sm['coordinate_error_median']), 'pointer_error_mean': r4(sm['coordinate_error_mean_when_both_pointer']),
                  'pointer_pairs': sm['pointer_pairs'], 'seconds_per_example': r4(lat), 'latency_scope': 'generate() only' if meta else 'preprocessing + generate(), from the training run', 'peak_gpu_memory_gib': round(mem, 2),
                  'predicted_types': dict(collections.Counter(x.get('pred_type', 'INVALID') for x in c['rows'][s]))}
        csv_rows.append({'model': m, 'trained_condition': COND[m], 'seed': s, 'inference': iid, 'role': ROLE[(m, iid)], 'eval': ev, 'source': 'new' if meta else 'reused', **{k: v for k, v in per[s].items() if k not in ('predicted_types', 'latency_scope')}})
    agg = {k: {'mean': round(float(np.mean([per[s][k] for s in c['seeds']])), 2), 'sd': round(float(np.std([per[s][k] for s in c['seeds']], ddof=1)), 2) if len(c['seeds']) > 1 else None}
           for k in ('step_accuracy', 'action_type_accuracy', 'balanced_accuracy', 'macro_f1', 'strict_validity', 'episode_macro_step_accuracy', 'invalid_outputs', 'seconds_per_example', 'peak_gpu_memory_gib')}
    pe = [per[s]['pointer_error_median'] for s in c['seeds'] if per[s]['pointer_error_median'] is not None]; agg['pointer_error_median'] = {'mean': r4(np.mean(pe)) if pe else None}
    ci = boot(c['step'].mean(0), c['eps']); cit = boot(c['type'].mean(0), c['eps'])
    out['cells'][f'{m}/{iid}/{ev}'] = {'model': m, 'inference': iid, 'role': ROLE[(m, iid)], 'eval': ev, 'n': len(c['ids']), 'episodes': len(set(c['eps'])), 'seeds': c['seeds'], 'source': c['source'], 'per_seed': per, 'across_seeds': agg,
                                       'step_accuracy_seed_mean_ci': ci, 'action_type_accuracy_seed_mean_ci': cit}
    csv_rows.append({'model': m, 'trained_condition': COND[m], 'seed': 'mean', 'inference': iid, 'role': ROLE[(m, iid)], 'eval': ev, 'source': '/'.join(c['source']), 'n': len(c['ids']), 'step_accuracy': ci[0], 'step_ci_low': ci[1], 'step_ci_high': ci[2],
                     'step_sd_across_seeds': agg['step_accuracy']['sd'], 'action_type_accuracy': cit[0], 'balanced_accuracy': agg['balanced_accuracy']['mean'], 'macro_f1': agg['macro_f1']['mean'], 'strict_validity': agg['strict_validity']['mean'],
                     'invalid_outputs': agg['invalid_outputs']['mean'], 'episode_macro_step_accuracy': agg['episode_macro_step_accuracy']['mean'], 'pointer_error_median': agg['pointer_error_median']['mean'], 'seconds_per_example': agg['seconds_per_example']['mean'],
                     'peak_gpu_memory_gib': agg['peak_gpu_memory_gib']['mean']})


def pair(ka, kb, mask=None):
    """seed-mean paired difference a - b on common ids and seeds; returns arrays (S x N diffs for step and type), eps, ids"""
    a, b = cells.get(ka), cells.get(kb)
    if a is None or b is None: return None
    seeds = [s for s in a['seeds'] if s in b['seeds']]; common = [i for i in a['ids'] if i in set(b['ids'])]
    if not seeds or not common: return None
    ia = {i: k for k, i in enumerate(a['ids'])}; ib = {i: k for k, i in enumerate(b['ids'])}; ja = [ia[i] for i in common]; jb = [ib[i] for i in common]; sa = [a['seeds'].index(s) for s in seeds]; sb = [b['seeds'].index(s) for s in seeds]
    ev = ka[2]; return {'seeds': seeds, 'ids': common, 'eps': np.array([META[ev][i]['episode_id'] for i in common]), 'a_step': a['step'][sa][:, ja], 'b_step': b['step'][sb][:, jb], 'a_type': a['type'][sa][:, ja], 'b_type': b['type'][sb][:, jb]}


def contrast(name, group, ka, kb):
    p = pair(ka, kb)
    if p is None: return
    d = p['a_step'] - p['b_step']; dt = p['a_type'] - p['b_type']
    lost = (p['a_step'] == 1) & (p['b_step'] == 0); gained = (p['a_step'] == 0) & (p['b_step'] == 1)
    out['contrasts'][name] = {'group': group, 'a': '/'.join(ka), 'b': '/'.join(kb), 'n': len(p['ids']), 'seeds': p['seeds'], 'step_diff_seed_mean_ci': boot(d.mean(0), p['eps']), 'step_diff_per_seed': [pct(x.mean()) for x in d],
                              'step_diff_sd_across_seeds': round(float(np.std([100 * x.mean() for x in d], ddof=1)), 2) if len(d) > 1 else None, 'type_diff_seed_mean_ci': boot(dt.mean(0), p['eps']),
                              'a_right_b_wrong_pct': pct(lost.mean()), 'a_wrong_b_right_pct': pct(gained.mean())}


V = 'validation'
CONTRASTS = [  # (name, group, a, b)  difference = a - b
    ('B: native - everything removed (marker)', 'primary', ('B', 'I2', V), ('B', 'I0_Bm', V)), ('B: native - history removed (marker)', 'primary', ('B', 'I2', V), ('B', 'I1_Bm', V)),
    ('B: goal kept - everything removed (marker)', 'primary', ('B', 'I1_Bm', V), ('B', 'I0_Bm', V)), ('C: native - instruction removed (marker)', 'primary', ('C', 'I3', V), ('C', 'I0_Cm', V)),
    ('B: native - everything removed (field removed)', 'robustness', ('B', 'I2', V), ('B', 'I0', V)), ('B: native - history removed (field removed)', 'robustness', ('B', 'I2', V), ('B', 'I1', V)),
    ('C: native - instruction removed (field removed)', 'robustness', ('C', 'I3', V), ('C', 'I0', V)), ('B: marker - field removed, everything', 'robustness', ('B', 'I0_Bm', V), ('B', 'I0', V)),
    ('B: marker - field removed, history', 'robustness', ('B', 'I1_Bm', V), ('B', 'I1', V)), ('C: marker - field removed', 'robustness', ('C', 'I0_Cm', V), ('C', 'I0', V)),
    ('C: goal+history substitute - instruction removed', 'substitution', ('C', 'I2', V), ('C', 'I0_Cm', V)), ('C: goal substitute - instruction removed', 'substitution', ('C', 'I1', V), ('C', 'I0_Cm', V)),
    ('C: native - goal+history substitute', 'substitution', ('C', 'I3', V), ('C', 'I2', V)), ('C: goal+history - goal substitute', 'substitution', ('C', 'I2', V), ('C', 'I1', V)),
    ('C: goal in instruction slot - goal canonical', 'substitution', ('C', 'I1_Cs', V), ('C', 'I1', V)), ('C: goal in instruction slot - instruction removed', 'substitution', ('C', 'I1_Cs', V), ('C', 'I0_Cm', V)),
    ('B: native - goal removed, history kept (marker)', 'exploratory', ('B', 'I2', V), ('B', 'IH_Bm', V)), ('B: history kept - everything removed (marker)', 'exploratory', ('B', 'IH_Bm', V), ('B', 'I0_Bm', V)),
    ('A: goal given (OOD) - native', 'OOD', ('A', 'I1', V), ('A', 'I0', V)), ('A: goal+history given (OOD) - native', 'OOD', ('A', 'I2', V), ('A', 'I0', V)), ('A: instruction given (OOD) - native', 'OOD', ('A', 'I3', V), ('A', 'I0', V)),
    ('B: instruction given (OOD) - native', 'OOD', ('B', 'I3', V), ('B', 'I2', V)), ('B: instruction given (OOD) - everything removed', 'OOD', ('B', 'I3', V), ('B', 'I0_Bm', V)),
    ('I0 input: B - A', 'cross-model', ('B', 'I0', V), ('A', 'I0', V)), ('I0 input: C - A', 'cross-model', ('C', 'I0', V), ('A', 'I0', V)), ('I2 input: C - B', 'cross-model', ('C', 'I2', V), ('B', 'I2', V)),
    ('I2 input: A - B', 'cross-model', ('A', 'I2', V), ('B', 'I2', V)), ('I3 input: B - C', 'cross-model', ('B', 'I3', V), ('C', 'I3', V)), ('I3 input: A - C', 'cross-model', ('A', 'I3', V), ('C', 'I3', V)),
    ('I1 input: C - B', 'cross-model', ('C', 'I1', V), ('B', 'I1', V)),
    ('A: native - image swapped', 'image-swap', ('A', 'I0', V), ('A', 'I0_swap', V)), ('B: native - image swapped', 'image-swap', ('B', 'I2', V), ('B', 'I2_swap', V)), ('C: native - image swapped', 'image-swap', ('C', 'I3', V), ('C', 'I3_swap', V)),
    ('probe set, B: native - everything removed (marker)', 'primary (probe set)', ('B', 'I2', 'probe_labelled'), ('B', 'I0_Bm', 'probe_labelled')), ('probe set, B: native - history removed (marker)', 'primary (probe set)', ('B', 'I2', 'probe_labelled'), ('B', 'I1_Bm', 'probe_labelled')),
    ('probe set, C: native - instruction removed (marker)', 'primary (probe set)', ('C', 'I3', 'probe_labelled'), ('C', 'I0_Cm', 'probe_labelled')), ('probe set, C: native - goal+history substitute', 'substitution (probe set)', ('C', 'I3', 'probe_labelled'), ('C', 'I2', 'probe_labelled'))]
for c in CONTRASTS: contrast(*c)


def recovery(name, m, sub, floor, ceil, ev=V, mask_fn=None):
    """(substitute - floor) / (native - floor), seed-mean, episode bootstrap of the ratio"""
    ks = [(m, x, ev) for x in (sub, floor, ceil)]
    if any(k not in cells for k in ks): return
    ids = [i for i in cells[ks[0]]['ids'] if all(i in set(cells[k]['ids']) for k in ks[1:]) and (mask_fn is None or mask_fn(META[ev][i]))]
    if len(ids) < 20: return
    arr = []
    for k in ks:
        ix = {i: j for j, i in enumerate(cells[k]['ids'])}; arr.append(cells[k]['step'][:, [ix[i] for i in ids]].mean(0))
    s, f, c = arr; eps = np.array([META[ev][i]['episode_id'] for i in ids]); u, inv = np.unique(eps, return_inverse=True); rng = np.random.default_rng(0); vals = []
    S, F, Cc, N = [np.bincount(inv, x, len(u)) for x in (s, f, c)] + [np.bincount(inv, minlength=len(u))]
    for _ in range(4000):
        b = rng.integers(0, len(u), len(u)); den = Cc[b].sum() - F[b].sum()
        if den > 0: vals.append((S[b].sum() - F[b].sum()) / den)
    den = c.mean() - f.mean()
    return {'n': len(ids), 'substitute': pct(s.mean()), 'floor': pct(f.mean()), 'native': pct(c.mean()), 'recovery_fraction': round(float((s.mean() - f.mean()) / den), 3) if den > 0 else None,
            'ci95': [round(float(np.quantile(vals, .025)), 3), round(float(np.quantile(vals, .975)), 3)] if vals else None}


for nm, args in (('C: goal+history for instruction', ('C', 'I2', 'I0_Cm', 'I3')), ('C: goal for instruction', ('C', 'I1', 'I0_Cm', 'I3')), ('C: goal in instruction slot', ('C', 'I1_Cs', 'I0_Cm', 'I3')),
                 ('B: goal only for goal+history', ('B', 'I1_Bm', 'I0_Bm', 'I2')), ('B: history only for goal+history', ('B', 'IH_Bm', 'I0_Bm', 'I2')), ('B: instruction (OOD) for goal+history', ('B', 'I3', 'I0_Bm', 'I2'))):
    r = recovery(nm, *args)
    if r: out['recovery'][nm] = r
    for a in ACTIONS:
        r = recovery(nm, *args, mask_fn=lambda x, a=a: x['target']['action'] == a)
        if r: out['recovery'][f'{nm} | {a}'] = r
# per action
for (m, iid, ev), c in sorted(cells.items()):
    if ev != V: continue
    ty = np.array([META[ev][i]['target']['action'] for i in c['ids']]); eps = np.array(c['eps']); o = {}
    for a in ACTIONS:
        k = ty == a
        if k.sum(): o[a] = {'support': int(k.sum()), 'interpretable': bool(k.sum() >= 30), 'step_accuracy_ci': boot(c['step'][:, k].mean(0), eps[k]), 'step_accuracy_per_seed': [pct(x[k].mean()) for x in c['step']], 'type_recall': pct(c['type'][:, k].mean())}
    out['per_action'][f'{m}/{iid}'] = o
for name, group, ka, kb in CONTRASTS:
    if ka[2] != V: continue
    p = pair(ka, kb)
    if p is None: continue
    ty = np.array([META[V][i]['target']['action'] for i in p['ids']]); d = (p['a_step'] - p['b_step']); o = {}
    for a in ACTIONS:
        k = ty == a
        if k.sum(): o[a] = {'support': int(k.sum()), 'interpretable': bool(k.sum() >= 30), 'step_diff_ci': boot(d[:, k].mean(0), p['eps'][k]), 'per_seed': [pct(x[k].mean()) for x in d]}
    out['per_action_contrasts'][name] = o
# probe categories (probe-labelled set: one step per episode, so the bootstrap is over steps)
PL = 'probe_labelled'
for m, iid in (('A', 'I0'), ('B', 'I2'), ('B', 'I1_Bm'), ('B', 'I0_Bm'), ('C', 'I3'), ('C', 'I2'), ('C', 'I0_Cm')):
    c = cells.get((m, iid, PL))
    if c is None: continue
    cell = np.array([META[PL][i]['probe_cell'] for i in c['ids']]); out['probe_cells'][f'level {m}/{iid}'] = {k: {'n': int((cell == k).sum()), 'step_accuracy': pct(c['step'][:, cell == k].mean()), 'per_seed': [pct(x[cell == k].mean()) for x in c['step']]} for k in CELLS}
for nm, ka, kb, focus in (('B drop when history removed', ('B', 'I2', PL), ('B', 'I1_Bm', PL), 'needs_history_given_goal'), ('B drop when goal and history removed', ('B', 'I2', PL), ('B', 'I0_Bm', PL), 'screen_alone'),
                          ('C drop when instruction removed', ('C', 'I3', PL), ('C', 'I0_Cm', PL), 'screen_alone'), ('C drop when instruction replaced by goal+history', ('C', 'I3', PL), ('C', 'I2', PL), 'needs_step_instruction')):
    p = pair(ka, kb)
    if p is None: continue
    cell = np.array([META[PL][i]['probe_cell'] for i in p['ids']]); d = (p['a_step'] - p['b_step']).mean(0); rng = np.random.default_rng(0); f = cell == focus
    bs = [rng.choice(d[f], f.sum()).mean() - rng.choice(d[~f], (~f).sum()).mean() for _ in range(4000)]
    out['probe_cells'][f'sensitivity: {nm}'] = {'by_cell': {k: {'n': int((cell == k).sum()), 'drop': boot(d[cell == k], np.arange((cell == k).sum())), 'per_seed': [pct(x[cell == k].mean()) for x in (p['a_step'] - p['b_step'])]} for k in CELLS},
                                                'focus_cell': focus, 'focus_minus_rest': [pct(d[f].mean() - d[~f].mean()), pct(np.quantile(bs, .025)), pct(np.quantile(bs, .975))]}
# episode level (validation)
ep_len = collections.Counter(r['episode_id'] for r in DATA[V]); app = {}
for r in DATA[V]:
    if r['target']['action'] == 'open_app': app.setdefault(r['episode_id'], r['target']['app_name'])
out['episode_level']['episodes'] = len(ep_len); out['episode_level']['episode_length_quantiles'] = [int(x) for x in np.quantile(list(ep_len.values()), [0, .25, .5, .75, 1])]; out['episode_level']['episodes_with_open_app_step'] = len(app); out['episode_level']['distinct_apps'] = len(set(app.values()))
for nm, ka, kb in (('C: native - instruction removed (marker)', ('C', 'I3', V), ('C', 'I0_Cm', V)), ('C: native - goal+history substitute', ('C', 'I3', V), ('C', 'I2', V)), ('C: goal+history substitute - instruction removed', ('C', 'I2', V), ('C', 'I0_Cm', V)),
                   ('B: native - everything removed (marker)', ('B', 'I2', V), ('B', 'I0_Bm', V)), ('B: native - history removed (marker)', ('B', 'I2', V), ('B', 'I1_Bm', V))):
    p = pair(ka, kb)
    if p is None: continue
    d = (p['a_step'] - p['b_step']).mean(0); eps = p['eps']; u = np.unique(eps); per_ep = np.array([d[eps == e].mean() for e in u]); o = {'per_episode_diff_quantiles_pct': [pct(x) for x in np.quantile(per_ep, [0, .1, .25, .5, .75, .9, 1])],
        'episodes_with_no_change_or_gain_pct': pct((per_ep <= 0).mean()), 'episodes_losing_more_than_half_pct': pct((per_ep > .5).mean()), 'per_episode_diff_sd_pct': pct(per_ep.std(ddof=1))}
    # is between-episode spread larger than chance? permutation: shuffle step-level diffs across episodes, keep episode sizes
    rng = np.random.default_rng(0); sizes = [int((eps == e).sum()) for e in u]; null = []
    for _ in range(2000):
        x = rng.permutation(d); k = 0; v = []
        for n_ in sizes: v.append(x[k:k + n_].mean()); k += n_
        null.append(np.std(v, ddof=1))
    o['between_episode_sd_permutation_p'] = round(float((np.array(null) >= per_ep.std(ddof=1)).mean()), 4); o['null_sd_mean_pct'] = pct(np.mean(null))
    sid = np.array([META[V][i]['step_id'] for i in p['ids']]); hl = np.array([len(META[V][i]['history']) for i in p['ids']]); el = np.array([ep_len[META[V][i]['episode_id']] for i in p['ids']]); last = np.array([META[V][i]['step_id'] == ep_len[META[V][i]['episode_id']] - 1 for i in p['ids']])
    o['by_step_position'] = {lab: {'n': int(k.sum()), 'diff_ci': boot(d[k], eps[k])} for lab, k in (('first step', sid == 0), ('steps 1-2', (sid >= 1) & (sid <= 2)), ('steps 3-5', (sid >= 3) & (sid <= 5)), ('steps 6+', sid >= 6), ('last step', last)) if k.sum() >= 20}
    o['by_episode_length'] = {lab: {'n': int(k.sum()), 'episodes': int(len(set(eps[k]))), 'diff_ci': boot(d[k], eps[k])} for lab, k in (('2-4 steps', el <= 4), ('5-6 steps', (el >= 5) & (el <= 6)), ('7+ steps', el >= 7)) if k.sum() >= 20}
    o['by_history_length'] = {str(h): {'n': int((hl == h).sum()), 'diff_ci': boot(d[hl == h], eps[hl == h])} for h in range(4) if (hl == h).sum() >= 20}
    has_app = np.array([META[V][i]['episode_id'] in app for i in p['ids']]); o['by_open_app_in_episode'] = {lab: {'n': int(k.sum()), 'episodes': int(len(set(eps[k]))), 'diff_ci': boot(d[k], eps[k])} for lab, k in (('episode has an open_app step', has_app), ('no open_app step', ~has_app)) if k.sum() >= 20}
    out['episode_level'][nm] = o; out['episode_level'].setdefault('per_episode', {})[nm] = {str(e): round(float(x), 4) for e, x in zip(u, per_ep)}
# seed x condition interaction: spread of per-seed differences against the episode interval width
for nm, c in out['contrasts'].items():
    if c['step_diff_sd_across_seeds'] is not None: out['seed_interaction'][nm] = {'per_seed': c['step_diff_per_seed'], 'range': round(max(c['step_diff_per_seed']) - min(c['step_diff_per_seed']), 1), 'sd': c['step_diff_sd_across_seeds'],
                                                                                  'episode_ci_half_width': round((c['step_diff_seed_mean_ci'][2] - c['step_diff_seed_mean_ci'][1]) / 2, 1), 'sign_consistent': len({np.sign(x) for x in c['step_diff_per_seed']}) == 1}
# regenerated native vs stored native (only when the new pipeline regenerated them)
for m in COND:
    for s in SEEDS:
        for ev in DATA:
            p = PRED / f'{COND[m]}_seed{s}' / NATIVE[m] / f'{ev}.jsonl'; q = RR / 'lora/runs' / f'{COND[m]}_seed{s}' / f'predictions_{ev}.jsonl'
            if p.exists():
                a = {x['source_id']: x for x in map(json.loads, p.read_text().splitlines())}; b = {x['source_id']: x for x in map(json.loads, q.read_text().splitlines())}; k = [i for i in a if i in b]
                out['native_regeneration_check'][f'{COND[m]}_seed{s}/{ev}'] = {'n': len(k), 'raw_identical': sum(a[i]['raw_output'] == b[i]['raw_output'] for i in k), 'step_correct_flips': sum(a[i]['step_correct'] != b[i]['step_correct'] for i in k),
                                                                              'step_accuracy_new': pct(np.mean([a[i]['step_correct'] for i in k])), 'step_accuracy_stored': pct(np.mean([b[i]['step_correct'] for i in k]))}
# input-independent priors estimated from the 4,000 training steps and scored on validation (what a model that ignores every input could get)
tr = [json.loads(l)['target'] for l in (RR / 'lora/data/train_subset.jsonl').read_text().splitlines()]; cl = np.array([[t['x'], t['y']] for t in tr if t['action'] == 'click'])
const = {'always click at the training median point': {'action': 'click', 'x': round(float(np.median(cl[:, 0])), 4), 'y': round(float(np.median(cl[:, 1])), 4)}, 'always wait': {'action': 'wait'}, 'always scroll ' + collections.Counter(t['direction'] for t in tr if t['action'] == 'scroll').most_common(1)[0][0]: {'action': 'scroll', 'direction': collections.Counter(t['direction'] for t in tr if t['action'] == 'scroll').most_common(1)[0][0]}}
for nm, pr in const.items():
    sc = [T.score(pr, r['target']) for r in DATA[V]]; out['priors'][nm] = {'prediction': pr, 'step_accuracy': pct(np.mean([x[1] for x in sc])), 'action_type_accuracy': pct(np.mean([x[0] for x in sc]))}
best = {'click': const['always click at the training median point'], 'scroll': list(const.values())[2], 'wait': {'action': 'wait'}, 'back': {'action': 'back'}}
out['priors']['oracle action type + best constant argument (upper bound for a type-only policy)'] = {'step_accuracy': pct(np.mean([T.score(best[r['target']['action']], r['target'])[1] if r['target']['action'] in best else False for r in DATA[V]]))}
out['priors']['validation_action_shares'] = {a: pct(np.mean([r['target']['action'] == a for r in DATA[V]])) for a in ACTIONS}
(HERE / f'{OUT}.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
keys = ['model', 'trained_condition', 'seed', 'inference', 'role', 'eval', 'source', 'n', 'step_accuracy', 'step_ci_low', 'step_ci_high', 'step_sd_across_seeds', 'action_type_accuracy', 'balanced_accuracy', 'macro_f1', 'strict_validity', 'invalid_outputs',
        'episode_macro_step_accuracy', 'pointer_error_median', 'pointer_error_mean', 'pointer_pairs', 'seconds_per_example', 'peak_gpu_memory_gib']
with open(HERE / f'{OUT}.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, keys, extrasaction='ignore'); w.writeheader(); w.writerows(csv_rows)
print('cells', len(out['cells']), 'contrasts', len(out['contrasts']))
for k, v in out['cells'].items(): print(k, v['role'], v['source'], v['step_accuracy_seed_mean_ci'], 'sd', v['across_seeds']['step_accuracy']['sd'], 'type', v['action_type_accuracy_seed_mean_ci'][0], 'valid', v['across_seeds']['strict_validity']['mean'])
for k, v in out['contrasts'].items(): print(v['group'], '|', k, v['step_diff_seed_mean_ci'], v['step_diff_per_seed'])
for k, v in out['recovery'].items():
    if '|' not in k: print('recovery', k, v)
