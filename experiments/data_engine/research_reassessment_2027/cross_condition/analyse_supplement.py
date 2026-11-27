"""Supplementary analyses (CPU, read-only): originally-correct subsets, per-example probe-to-VLM association (H5), predicted-type
shifts, format-versus-information decomposition. Writes supplement_results.json. Seeds are never pooled as episodes."""
import collections, json, pathlib
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parent
SEEDS = [20261125, 20261126, 20261127]; COND = {'A': 'screen', 'B': 'goal_history', 'C': 'step'}; NATIVE = {'A': 'I0', 'B': 'I2', 'C': 'I3'}; V, PL = 'validation', 'probe_labelled'
DATA = {ev: [json.loads(l) for l in (RR / 'lora/data' / fn).read_text().splitlines()] for ev, fn in ((V, 'eval_validation.jsonl'), (PL, 'eval_probe_labelled.jsonl'))}
pct = lambda x: round(100 * float(x), 1); r3 = lambda x: round(float(x), 3)


def rows(m, s, iid, ev):
    p = HERE / 'predictions' / f'{COND[m]}_seed{s}' / iid / f'{ev}.jsonl'
    if not p.exists() and iid == NATIVE[m]: p = RR / 'lora/runs' / f'{COND[m]}_seed{s}' / f'predictions_{ev}.jsonl'
    if not p.exists(): return None
    x = [json.loads(l) for l in p.read_text().splitlines()]; assert [a['source_id'] for a in x] == [r['source_id'] for r in DATA[ev]]; return x


def arr(m, iid, ev, key='step_correct'):
    x = [rows(m, s, iid, ev) for s in SEEDS]
    return None if any(v is None for v in x) else np.array([[float(a[key]) for a in v] for v in x])


out = {}
# ---------- 1. originally-correct subsets (validation; per checkpoint, i.e. per seed) ----------
eps = np.array([r['episode_id'] for r in DATA[V]]); u, inv = np.unique(eps, return_inverse=True); rng = np.random.default_rng(0); B = rng.integers(0, len(u), (4000, len(u)))
CELLS = {'A': ['I1', 'I2', 'I3', 'I0_swap'], 'B': ['I0_Bm', 'I1_Bm', 'IH_Bm', 'I0', 'I1', 'I3', 'I2_swap'], 'C': ['I0_Cm', 'I0', 'I2', 'I1', 'I1_Cs', 'I3_swap']}


def ratio_ci(num, den):  # num, den: seeds x steps; ratio of sums, episodes resampled, seeds kept together
    N = np.array([np.bincount(inv, x, len(u)) for x in num]).sum(0); D = np.array([np.bincount(inv, x, len(u)) for x in den]).sum(0); b = N[B].sum(1) / np.maximum(D[B].sum(1), 1e-9)
    return [pct(num.sum() / den.sum()), pct(np.quantile(b, .025)), pct(np.quantile(b, .975))]


sub = {}
for m, cells in CELLS.items():
    nat = arr(m, NATIVE[m], V)
    for iid in cells:
        x = arr(m, iid, V)
        if x is None: continue
        ok, bad = nat == 1, nat == 0
        sub[f'{m}/{iid}'] = {'all_examples_step_accuracy': pct(x.mean()), 'native_step_accuracy': pct(nat.mean()), 'native_correct_n_per_seed': [int(k.sum()) for k in ok], 'native_wrong_n_per_seed': [int(k.sum()) for k in bad],
                             'retained_given_native_correct': ratio_ci(x * ok, ok.astype(float)), 'retained_per_seed': [pct((a * k).sum() / k.sum()) for a, k in zip(x, ok)],
                             'correct_given_native_wrong': ratio_ci(x * bad, bad.astype(float)), 'gained_per_seed': [pct((a * k).sum() / k.sum()) for a, k in zip(x, bad)],
                             'drop_all_examples_points': pct(nat.mean() - x.mean()), 'drop_within_native_correct_points': pct(1 - (x * ok).sum() / ok.sum())}
out['originally_correct_subsets'] = sub
# ---------- 2. predicted action types per cell (what the model does when an input is removed) ----------
TY = ['click', 'scroll', 'wait', 'type', 'open_app', 'back', 'long_press', 'home', 'INVALID']; first = np.array([r['step_id'] == 0 for r in DATA[V]]); pt = {}
for m in COND:
    for iid in [NATIVE[m]] + CELLS[m]:
        x = [rows(m, s, iid, V) for s in SEEDS]
        if any(v is None for v in x): continue
        P = np.array([[a.get('pred_type', 'INVALID') for a in v] for v in x])
        pt[f'{m}/{iid}'] = {'all': {t: pct((P == t).mean()) for t in TY if (P == t).any()}, 'first_step_of_episode': {t: pct((P[:, first] == t).mean()) for t in TY if (P[:, first] == t).any()},
                            'later_steps': {t: pct((P[:, ~first] == t).mean()) for t in TY if (P[:, ~first] == t).any()}}
pt['truth'] = {'all': {t: pct(np.mean([r['target']['action'] == t for r in DATA[V]])) for t in TY[:7]}, 'first_step_of_episode': dict(collections.Counter(r['target']['action'] for r in DATA[V] if r['step_id'] == 0)),
               'later_steps': {t: pct(np.mean([r['target']['action'] == t for r in DATA[V] if r['step_id'] > 0])) for t in TY[:7]}}
out['predicted_action_types'] = pt
# marker 'none' for history: accuracy split by whether the step really is a first step
hb = {}
for iid in ('I2', 'I1_Bm', 'I1', 'I0_Bm', 'I0'):
    x = arr('B', iid, V); hb[iid] = {'first_step (n=%d)' % first.sum(): pct(x[:, first].mean()), 'later_steps (n=%d)' % (~first).sum(): pct(x[:, ~first].mean())}
out['B_by_step_position'] = hb
# ---------- 3. format versus information ----------
M = {m: {i: pct(arr(m, i, V).mean()) for i in ('I0', 'I1', 'I2', 'I3')} for m in COND}; G = np.array([[M[m][i] for i in ('I0', 'I1', 'I2', 'I3')] for m in 'ABC'])
gm = G.mean(); ss_tot = ((G - gm) ** 2).sum(); ss_col = 3 * ((G.mean(0) - gm) ** 2).sum(); ss_row = 4 * ((G.mean(1) - gm) ** 2).sum()
out['matrix'] = {'cells': M, 'row_means_by_training': {m: r3(v) for m, v in zip('ABC', G.mean(1))}, 'column_means_by_inference_input': {i: r3(v) for i, v in zip(('I0', 'I1', 'I2', 'I3'), G.mean(0))},
                 'share_of_variance': {'inference_input': r3(ss_col / ss_tot), 'training_condition': r3(ss_row / ss_tot), 'interaction': r3(1 - (ss_col + ss_row) / ss_tot)},
                 'native_gap_C_minus_A': r3(M['C']['I3'] - M['A']['I0']), 'of_which_available_to_A_by_giving_it_the_instruction': r3(M['A']['I3'] - M['A']['I0']), 'of_which_specific_to_training_on_instructions': r3(M['C']['I3'] - M['A']['I3']),
                 'native_gap_B_minus_A': r3(M['B']['I2'] - M['A']['I0']), 'B_gap_available_to_A_by_giving_it_goal_history': r3(M['A']['I2'] - M['A']['I0']), 'B_gap_specific_to_training': r3(M['B']['I2'] - M['A']['I2'])}
# ---------- 4. H5: per-example association between the frozen probe and the fine-tuned VLM (600 held-out steps, one per episode) ----------
src_index = {json.loads(l)['source_id']: i for i, l in enumerate(open(RR.parent / 'v2/A/records.jsonl'))}; idx = np.array([src_index[r['source_id']] for r in DATA[PL]])
Z = [np.load(RR / 'audit' / f) for f in ('ladder_train_oof.npz', 'ladder_train_oof_seedoff200.npz', 'ladder_train_oof_seedoff300.npz')]
pr = {k: np.array([z[k][idx] for z in Z]) for k in ('S', 'S_G', 'S_G_H3', 'S_L')}  # probe seeds x 600, out-of-fold (probe never trained on the step's episode)
cellname = ['screen_alone', 'needs_goal', 'needs_history_given_goal', 'needs_step_instruction', 'unresolved_by_probe']; cell = np.array([cellname.index(r['probe_cell']) for r in DATA[PL]]); assert (Z[0]['first'][idx] == cell).all()
natural = np.bincount(Z[0]['first'][np.array([json.loads(l)['split'] == 'train' for l in open(RR.parent / 'v2/A/records.jsonl')])], minlength=5) ; natural = natural / natural.sum(); w = natural[cell] / (np.bincount(cell, minlength=5) / len(cell))[cell]; w = w / w.sum()
act = np.array([r['target']['action'] for r in DATA[PL]]); n = len(cell)
vlm = {'A native correct': arr('A', 'I0', PL), 'B native correct': arr('B', 'I2', PL), 'C native correct': arr('C', 'I3', PL), 'C correct without instruction': arr('C', 'I0_Cm', PL), 'B correct without goal and history': arr('B', 'I0_Bm', PL)}
vlm.update({'C drop when instruction removed': vlm['C native correct'] - arr('C', 'I0_Cm', PL), 'C drop when instruction replaced by goal+history': vlm['C native correct'] - arr('C', 'I2', PL),
            'B drop when goal and history removed': vlm['B native correct'] - arr('B', 'I0_Bm', PL), 'B drop when history removed': vlm['B native correct'] - arr('B', 'I1_Bm', PL),
            'VLM gain from instruction across models (C native - A native)': vlm['C native correct'] - vlm['A native correct'], 'VLM gain from goal+history across models (B native - A native)': vlm['B native correct'] - vlm['A native correct']})
probe = {'S (screen-only probe right)': pr['S'], 'S+G+H3 probe right': pr['S_G_H3'], 'S+L probe right': pr['S_L'], 'probe instruction gain (S+L - S)': pr['S_L'] - pr['S'], 'probe goal+history gain (S+G+H3 - S)': pr['S_G_H3'] - pr['S'],
         'probe history gain (S+G+H3 - S+G)': pr['S_G_H3'] - pr['S_G'], 'probe substitution gap (S+L - S+G+H3)': pr['S_L'] - pr['S_G_H3']}
PAIRS = [('S (screen-only probe right)', 'A native correct', 'level'), ('S+G+H3 probe right', 'B native correct', 'level'), ('S+L probe right', 'C native correct', 'level'), ('S (screen-only probe right)', 'C correct without instruction', 'level'),
         ('S (screen-only probe right)', 'B correct without goal and history', 'level'), ('probe instruction gain (S+L - S)', 'C drop when instruction removed', 'sensitivity'), ('S (screen-only probe right)', 'C drop when instruction removed', 'sensitivity'),
         ('probe goal+history gain (S+G+H3 - S)', 'B drop when goal and history removed', 'sensitivity'), ('probe history gain (S+G+H3 - S+G)', 'B drop when history removed', 'sensitivity'),
         ('probe substitution gap (S+L - S+G+H3)', 'C drop when instruction replaced by goal+history', 'sensitivity'), ('probe instruction gain (S+L - S)', 'VLM gain from instruction across models (C native - A native)', 'between-model gain'),
         ('probe goal+history gain (S+G+H3 - S)', 'VLM gain from goal+history across models (B native - A native)', 'between-model gain')]
dummies = np.array([act == a for a in sorted(set(act))], float).T


def wcorr(x, y, ww):
    mx, my = (ww * x).sum(), (ww * y).sum(); cx, cy = x - mx, y - my; d = np.sqrt((ww * cx * cx).sum() * (ww * cy * cy).sum()); return float((ww * cx * cy).sum() / d) if d > 0 else float('nan')


def resid(v, ww, dm):  # remove action-type means (weighted)
    o = v.copy()
    for j in range(dm.shape[1]):
        k = dm[:, j] == 1
        if k.any(): o[k] = v[k] - (ww[k] * v[k]).sum() / ww[k].sum()
    return o


def auc(score, y, ww):  # weighted AUC for a binary target
    pos, neg = y == 1, y == 0
    if pos.sum() == 0 or neg.sum() == 0: return float('nan')
    d = score[pos][:, None] - score[neg][None, :]; W = ww[pos][:, None] * ww[neg][None, :]; return float((W * ((d > 0) + .5 * (d == 0))).sum() / W.sum())


def stats(x, y, ww, dm):
    yb = (y >= 2 / 3).astype(float)  # target true in at least 2 of 3 VLM seeds
    return wcorr(x, y, ww), wcorr(resid(x, ww, dm), resid(y, ww, dm), ww), auc(x, yb, ww)


h5 = {'n_steps': n, 'episodes': len({r['episode_id'] for r in DATA[PL]}), 'natural_cell_shares': {c: r3(v) for c, v in zip(cellname, natural)}, 'pairs': {}, 'note': 'r = Pearson correlation between the 3-seed mean probe score and the 3-seed mean VLM outcome; '
      'partial r removes action-type means from both; AUC is for the VLM outcome holding in at least 2 of 3 seeds. Intervals: bootstrap over the 600 steps (= 600 episodes). "natural" reweights the stratified sample to the train distribution of probe categories.'}
bi = np.random.default_rng(1).integers(0, n, (2000, n)); uw = np.full(n, 1 / n)
for pk, vk, kind in PAIRS:
    x, y = probe[pk].mean(0), vlm[vk].mean(0); o = {'kind': kind}
    for nm, ww in (('stratified_sample', uw), ('natural_distribution', w)):
        pt_ = stats(x, y, ww, dummies); bs = np.array([stats(x[b], y[b], ww[b] / ww[b].sum(), dummies[b]) for b in bi])
        o[nm] = {k: [r3(pt_[j]), r3(np.nanquantile(bs[:, j], .025)), r3(np.nanquantile(bs[:, j], .975))] for j, k in enumerate(('r', 'partial_r_given_action_type', 'auc'))}
        yb = (y >= 2 / 3); o[nm]['share_of_steps_where_outcome_holds'] = pct((ww * yb).sum())
        # variance explained: action type alone, probe alone, both (weighted least squares)
        def r2(F):
            F = np.column_stack([F, np.ones(n)]); sw = np.sqrt(ww); beta = np.linalg.lstsq(F * sw[:, None], y * sw, rcond=None)[0]; res = y - F @ beta; return 1 - (ww * res ** 2).sum() / (ww * (y - (ww * y).sum()) ** 2).sum()
        o[nm]['r2'] = {'action_type_only': r3(r2(dummies[:, 1:])), 'probe_only': r3(r2(x[:, None])), 'action_type_plus_probe': r3(r2(np.column_stack([dummies[:, 1:], x])))}
    # outcome by probe score level (stratified sample): what a practitioner would see
    o['vlm_outcome_by_probe_score'] = {str(round(float(lv), 2)): {'n': int((np.isclose(x, lv, atol=1e-3)).sum()), 'mean_vlm_outcome_pct': pct(y[np.isclose(x, lv, atol=1e-3)].mean())} for lv in sorted(set(np.round(x, 4)))}
    # reliability ceilings: how well one seed of each side predicts another seed of the same side
    ps, vs = probe[pk], vlm[vk]; o['probe_seed_to_seed_r'] = r3(np.mean([wcorr(ps[i], ps[j], uw) for i in range(3) for j in range(i)])); o['vlm_seed_to_seed_r'] = r3(np.mean([wcorr(vs[i], vs[j], uw) for i in range(3) for j in range(i)]))
    sb = lambda r: 3 * r / (1 + 2 * r) if r > 0 else float('nan'); o['r_corrected_for_seed_noise'] = r3(o['stratified_sample']['r'][0] / np.sqrt(sb(o['probe_seed_to_seed_r']) * sb(o['vlm_seed_to_seed_r'])))
    o['single_seed_probe_vs_single_seed_vlm_r'] = r3(np.mean([wcorr(ps[i], vs[j], uw) for i in range(3) for j in range(3)])); h5['pairs'][f'{pk}  ->  {vk}'] = o
# does the probe add anything over the trivially available baseline "what action type is it"? and over the screenshot-only VLM itself?
h5['five_way_category_vs_vlm'] = {}
for vk in ('C drop when instruction removed', 'B drop when goal and history removed', 'B drop when history removed', 'C drop when instruction replaced by goal+history', 'A native correct'):
    y = vlm[vk].mean(0); cd = np.array([cell == k for k in range(5)], float).T
    def r2(F, ww=uw):
        F = np.column_stack([F, np.ones(n)]); beta = np.linalg.lstsq(F, y, rcond=None)[0]; res = y - F @ beta; return 1 - (res ** 2).sum() / ((y - y.mean()) ** 2).sum()
    h5['five_way_category_vs_vlm'][vk] = {'r2_category_only': r3(r2(cd[:, 1:])), 'r2_action_type_only': r3(r2(dummies[:, 1:])), 'r2_both': r3(r2(np.column_stack([cd[:, 1:], dummies[:, 1:]]))), 'mean_by_category_pct': {cellname[k]: pct(y[cell == k].mean()) for k in range(5)}}
h5['probe_category_by_action_type'] = {a: {cellname[k]: int(((act == a) & (cell == k)).sum()) for k in range(5)} for a in sorted(set(act))}
out['h5_probe_to_vlm'] = h5
(HERE / 'supplement_results.json').write_text(json.dumps(out, indent=1))
print('== originally-correct subsets');  [print(k, {a: v[a] for a in ('all_examples_step_accuracy', 'native_step_accuracy', 'retained_given_native_correct', 'retained_per_seed', 'correct_given_native_wrong', 'gained_per_seed')}) for k, v in sub.items()]
print('== predicted types'); [print(k, v['all']) for k, v in pt.items()]; print('B by step position', hb); print('first-step truth', pt['truth']['first_step_of_episode']); print('B/I1_Bm later steps', pt['B/I1_Bm']['later_steps'], 'B/I1 later', pt['B/I1']['later_steps'])
print('== matrix', json.dumps(out['matrix']))
print('== H5')
for k, v in h5['pairs'].items(): print(k, '|', v['kind'], '| strat', v['stratified_sample']['r'], 'partial', v['stratified_sample']['partial_r_given_action_type'], 'auc', v['stratified_sample']['auc'], '| natural r', v['natural_distribution']['r'], 'partial', v['natural_distribution']['partial_r_given_action_type'], 'auc', v['natural_distribution']['auc'], '| r2', v['natural_distribution']['r2'], '| ceilings', v['probe_seed_to_seed_r'], v['vlm_seed_to_seed_r'], '| by score', v['vlm_outcome_by_probe_score'])
print(json.dumps(h5['five_way_category_vs_vlm'])); 
