"""Evaluator for the wrong-context run (CPU). Joins model-side predictions with recipient and donor targets, which exist ONLY here.
usage: wrong_analyse.py RUN_ID        writes runs/RUN_ID/evaluator/**.eval.jsonl and runs/RUN_ID/results.json"""
import collections, json, math, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; X = HERE.parent; RR = X.parent; sys.path.insert(0, str(RR / 'lora')); sys.path.insert(0, str(HERE))
import train_masked as T  # noqa: E402
import wrong_interventions as W  # noqa: E402
RUN = HERE / 'runs' / sys.argv[1]; SEEDS = [20261125, 20261126, 20261127]; NAME = {'screen': 'A', 'goal_history': 'B', 'step': 'C'}; NATIVE = {'screen': 'I0', 'goal_history': 'I2', 'step': 'I3'}
POINTER = ('click', 'long_press'); ANY_SCREEN = ('scroll', 'back', 'wait', 'open_app', 'type', 'home'); ACTIONS = ['click', 'scroll', 'wait', 'type', 'open_app', 'back']
val = [json.loads(l) for l in (RR / 'lora/data/eval_validation.jsonl').read_text().splitlines()]; BY = {r['source_id']: r for r in val}; pct = lambda x: None if x is None or (isinstance(x, float) and math.isnan(x)) else round(100 * float(x), 1)
jl = lambda p: [json.loads(l) for l in pathlib.Path(p).read_text().splitlines()]


def stored(c, s, iid):
    p = X / 'predictions' / f'{c}_seed{s}' / iid / 'validation.jsonl'
    if not p.exists() and iid == NATIVE[c]: p = RR / 'lora/runs' / f'{c}_seed{s}' / 'predictions_validation.jsonl'
    return {x['source_id']: x for x in jl(p)}


def notext_cell(c, cell):  # the checkpoint's own behaviour without the replaced text
    if c == 'step': return 'I0_Cm'
    if c == 'screen': return 'I0'
    return 'IH_Bm' if cell.startswith('I2_wronggoal') else 'I0'


def same_action(a, b):  # two parsed predictions
    if a is None or b is None or a['action'] != b['action']: return False
    if a['action'] in POINTER: return math.dist([a['x'], a['y']], [b['x'], b['y']]) <= T.RADIUS
    return T.score(a, b)[1]


def boot2(x, rec_ep, don_ep, mask=None, n=4000, seed=0):
    """mean of x (seed-averaged per step) with a two-way bootstrap over recipient and donor episodes; mask restricts the steps"""
    x = np.asarray(x, float); m = np.ones(len(x), bool) if mask is None else np.asarray(mask, bool)
    if m.sum() == 0: return [None, None, None]
    ur, ir = np.unique(rec_ep, return_inverse=True); ud, idd = np.unique(don_ep, return_inverse=True); rng = np.random.default_rng(seed)
    cr = rng.multinomial(len(ur), np.full(len(ur), 1 / len(ur)), n); cd = rng.multinomial(len(ud), np.full(len(ud), 1 / len(ud)), n); wgt = cr[:, ir] * cd[:, idd] * m
    den = wgt.sum(1); ok = den > 0; b = (wgt[ok] * x).sum(1) / den[ok]
    return [pct(x[m].mean()), pct(np.quantile(b, .025)), pct(np.quantile(b, .975))]


out = {'run': RUN.name, 'cells': {}, 'reference': {}, 'contrasts': {}, 'notes': {}}; IND = ['valid', 'rec_type', 'rec_step', 'd_type', 'd_full', 'n_type', 'n_full', 'native_type_same', 'cat']
CATS = ['true action', 'donor action', 'donor type, own target', 'donor type, other argument', 'same as no-text prediction', 'other', 'invalid']
store = {}
for c in W.DESIGN:
    for cell, layout_status in W.DESIGN[c]:
        per_seed = {}
        for s in SEEDS:
            pf = RUN / 'predictions' / f'{c}_seed{s}' / cell / 'validation.jsonl'
            if not pf.exists() or not pf.with_name('validation.meta.json').exists(): continue
            P = jl(pf); N = stored(c, s, notext_cell(c, cell)); NAT = stored(c, s, NATIVE[c]); recs = []
            for p in P:
                r, d = BY[p['source_id']], BY[p['donor_source_id']]; R, D = r['target'], d['target']; pred = p.get('parsed') if p['valid'] else None; npred = N[p['source_id']].get('parsed'); natp = NAT[p['source_id']]
                e = {'source_id': p['source_id'], 'episode_id': r['episode_id'], 'donor_source_id': d['source_id'], 'donor_episode_id': d['episode_id'], 'recipient_target': R, 'donor_target': D, 'prediction': pred, 'raw_output': p['raw_output'],
                     'no_text_prediction': npred, 'native_step_correct': bool(natp['step_correct']), 'valid': bool(p['valid']), 'pair_identical_action': R == D, 'pair_same_type': R['action'] == D['action'],
                     'donor_kind': 'any-screen' if D['action'] in ANY_SCREEN else 'needs-element'}
                if pred is None: e.update(rec_type=False, rec_step=False, d_type=False, d_full=(None if D['action'] in POINTER else False), n_type=False, n_full=False, native_type_same=False)
                else:
                    tc, sc, _ = T.score(pred, R); e.update(rec_type=tc, rec_step=sc, d_type=pred['action'] == D['action'], d_full=(None if D['action'] in POINTER else T.score(pred, D)[1]),
                                                           n_type=npred is not None and pred['action'] == npred['action'], n_full=same_action(pred, npred), native_type_same=natp.get('pred_type') == pred['action'])
                e['cat'] = ('invalid' if pred is None else 'true action' if e['rec_step'] else 'donor action' if e['d_full'] else 'donor type, own target' if (D['action'] in POINTER and e['d_type']) else
                            'donor type, other argument' if e['d_type'] else 'same as no-text prediction' if e['n_full'] else 'other')
                recs.append(e)
            dest = RUN / 'evaluator' / f'{c}_seed{s}' / cell; dest.mkdir(parents=True, exist_ok=True); (dest / 'validation.eval.jsonl').write_text(''.join(json.dumps(e, ensure_ascii=False) + '\n' for e in recs)); per_seed[s] = recs
        if not per_seed: continue
        seeds = sorted(per_seed); ids = [e['source_id'] for e in per_seed[seeds[0]]]; assert all([e['source_id'] for e in per_seed[s]] == ids for s in seeds); base = per_seed[seeds[0]]
        rec_ep = np.array([e['episode_id'] for e in base]); don_ep = np.array([e['donor_episode_id'] for e in base]); rt = np.array([e['recipient_target']['action'] for e in base]); dt = np.array([e['donor_target']['action'] for e in base])
        ident = np.array([e['pair_identical_action'] for e in base]); same = np.array([e['pair_same_type'] for e in base]); anys = np.array([e['donor_kind'] == 'any-screen' for e in base])
        A = {k: np.array([[np.nan if e[k] is None else float(e[k]) for e in per_seed[s]] for s in seeds]) for k in IND[:-1]}; cat = np.array([[e['cat'] for e in per_seed[s]] for s in seeds]); nat = np.array([[e['native_step_correct'] for e in per_seed[s]] for s in seeds], float)
        sm = {k: np.nanmean(v, 0) for k, v in A.items()}; informative = ~ident
        def block(mask, with_seed=True):
            o = {'n': int(mask.sum())}
            for k, lab in (('rec_step', 'true_action_step'), ('rec_type', 'true_action_type'), ('d_type', 'donor_type_agreement'), ('n_full', 'same_as_no_text_full'), ('n_type', 'same_as_no_text_type'), ('valid', 'valid')):
                o[lab] = boot2(sm[k], rec_ep, don_ep, mask)
                if with_seed: o[lab + '_per_seed'] = [pct(v[mask].mean()) if mask.sum() else None for v in A[k]]
            m2 = mask & ~np.isin(dt, POINTER); o['donor_full_agreement_non_pointer_donors'] = boot2(np.nan_to_num(sm['d_full']), rec_ep, don_ep, m2); o['non_pointer_donors_n'] = int(m2.sum())
            if with_seed: o['donor_full_agreement_per_seed'] = [pct(np.nan_to_num(v)[m2].mean()) if m2.sum() else None for v in A['d_full']]
            o['categories_pct'] = {k: pct((cat[:, mask] == k).mean()) if mask.sum() else None for k in CATS}; return o
        res = {'model': NAME[c], 'trained_condition': c, 'cell': cell, 'layout_status': layout_status, 'seeds': seeds, 'n': len(ids), 'pairs_identical_action': int(ident.sum()), 'pairs_same_type': int(same.sum()), 'invalid_outputs_per_seed': [int((v == 0).sum()) for v in A['valid']],
               'all_pairs': block(np.ones(len(ids), bool)), 'informative_pairs (donor action differs from the true action)': block(informative), 'identical_action_pairs (reported separately)': block(ident, False),
               'same_type_pairs': block(same & informative, False), 'different_type_pairs': block(~same), 'donor_can_be_done_on_any_screen': block(anys & informative, False), 'donor_needs_a_particular_element': block(~anys & informative, False),
               'by_donor_action': {a: block((dt == a) & informative, False) for a in ACTIONS if ((dt == a) & informative).sum()}, 'by_recipient_action': {a: block((rt == a) & informative, False) for a in ACTIONS if ((rt == a) & informative).sum()}}
        # per donor action: of the predictions that took the donor's TYPE, how many also took its argument (semantic content beyond the type)
        res['argument_following_given_type'] = {}
        for a in ('scroll', 'type', 'open_app'):
            k = (dt == a) & informative
            if k.sum(): num = np.nansum(A['d_full'][:, k]); den = np.nansum(A['d_type'][:, k]); res['argument_following_given_type'][a] = {'donor_steps': int(k.sum()), 'took_type_pct': pct(A['d_type'][:, k].mean()), 'took_full_action_pct': pct(np.nan_to_num(A['d_full'][:, k]).mean()), 'full_given_type_pct': pct(num / den) if den else None}
        # click donors given to click recipients (random pairing): does the click still land on the TRUE target?
        k = (dt == 'click') & (rt == 'click')
        if k.sum(): res['click_donor_on_click_recipient'] = {'n': int(k.sum()), 'still_hits_true_target': boot2(sm['rec_step'], rec_ep, don_ep, k), 'predicts_click': pct(A['d_type'][:, k].mean()), 'same_point_as_no_text_prediction': pct(A['n_full'][:, k].mean()),
                                                              'native_click_accuracy_on_these_steps': pct(nat[:, k].mean())}
        # originally-correct / originally-wrong subsets (per checkpoint = per seed), ratio of sums, two-way weights
        sub = {}
        for lab, sel in (('originally_correct', nat == 1), ('originally_wrong', nat == 0)):
            o = {'n_per_seed': [int(v.sum()) for v in sel]}
            for k, nm in (('rec_step', 'true_action_step'), ('d_type', 'donor_type_agreement'), ('n_full', 'same_as_no_text_full')):
                num = (A[k] * sel * informative).sum(0); den = (sel * informative).sum(0).astype(float); ur, ir = np.unique(rec_ep, return_inverse=True); ud, idd = np.unique(don_ep, return_inverse=True); rng = np.random.default_rng(0)
                wgt = rng.multinomial(len(ur), np.full(len(ur), 1 / len(ur)), 4000)[:, ir] * rng.multinomial(len(ud), np.full(len(ud), 1 / len(ud)), 4000)[:, idd]; b = (wgt * num).sum(1) / np.maximum((wgt * den).sum(1), 1e-9)
                o[nm] = [pct(num.sum() / den.sum()), pct(np.quantile(b, .025)), pct(np.quantile(b, .975))]
            sub[lab] = o
        res['subsets'] = sub; out['cells'][f'{NAME[c]}/{cell}'] = res; store[(c, cell)] = (sm, A, rec_ep, don_ep, informative, ident)
# reference accuracies on the same steps: native and no-text (already measured)
for c in W.DESIGN:
    for iid in sorted({NATIVE[c]} | {notext_cell(c, x) for x, _ in W.DESIGN[c]} | ({'I3'} if c != 'step' else set()) | ({'I0'} if c == 'step' else set())):
        try: v = np.array([[float(stored(c, s, iid)[r['source_id']]['step_correct']) for r in val] for s in SEEDS])
        except FileNotFoundError: continue
        out['reference'][f'{NAME[c]}/{iid}'] = {'step_accuracy': pct(v.mean()), 'per_seed': [pct(x.mean()) for x in v]}
# paired contrasts on recipient steps
def contrast(nm, ka, kb, key):
    if ka not in store or kb not in store: return
    a, b = store[ka], store[kb]; d = np.nan_to_num(a[0][key]) - np.nan_to_num(b[0][key]); out['contrasts'][nm] = {'diff': boot2(d, a[2], np.char.add(a[3].astype(str), b[3].astype(str))), 'per_seed': [pct((np.nan_to_num(x) - np.nan_to_num(y)).mean()) for x, y in zip(a[1][key], b[1][key])]}
for c in ('step', 'screen'):
    for key, lab in (('rec_step', 'true-action accuracy'), ('d_type', 'donor type agreement')): contrast(f'{NAME[c]}: mismatched - random, {lab}', (c, 'I3_wrongstep_mismatched'), (c, 'I3_wrongstep_random'), key)
for key, lab in (('rec_step', 'true-action accuracy'), ('d_type', 'donor type agreement')): contrast(f'B goal: mismatched - random, {lab}', ('goal_history', 'I2_wronggoal_mismatched'), ('goal_history', 'I2_wronggoal_random'), key)
for cell in ('I3_wrongstep_random', 'I3_wrongstep_mismatched'):
    for key, lab in (('d_type', 'donor type agreement'), ('rec_step', 'true-action accuracy')): contrast(f'{cell}: C - A, {lab}', ('step', cell), ('screen', cell), key)
(RUN / 'results.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
for k, v in out['cells'].items():
    b = v['informative_pairs (donor action differs from the true action)']; print(k, v['layout_status'], 'seeds', len(v['seeds']), 'n', b['n'], '| true', b['true_action_step'], '| donor type', b['donor_type_agreement'], '| donor full (non-pointer, n=%d)' % b['non_pointer_donors_n'], b['donor_full_agreement_non_pointer_donors'],
                                                                           '| same as no-text', b['same_as_no_text_full'], '| cats', b['categories_pct'])
print(out['reference']); [print(k, v) for k, v in out['contrasts'].items()]
