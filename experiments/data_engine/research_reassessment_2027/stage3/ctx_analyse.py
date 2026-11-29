"""Stage-3 analysis across the five training conditions (CPU; targets are read only here, never by a model-side process).
  A screenshot only | B goal + history | C step instruction | M mix50 (instruction in half the examples) | L lowlevel (goal + history + instruction)
Every number: 690 validation steps, seed-averaged per step, 95% episode bootstrap (4,000 draws); wrong-instruction cells use a
two-way bootstrap over recipient and donor episodes; seeds are never pooled as if they were more data. Invalid outputs count as wrong.
usage: ctx_analyse.py EVAL_RUN_ID      writes ctx_results.json"""
import collections, json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parent; X = RR / 'cross_condition'; sys.path.insert(0, str(RR / 'lora'))
import train_masked as T  # noqa: E402
RUN = sys.argv[1] if len(sys.argv) > 1 else 'ctx_20261128b'; SEEDS = [20261125, 20261126, 20261127]; D = HERE / 'dose_response'
OLD = {'A': 'screen', 'B': 'goal_history', 'C': 'step'}; NEW = {'M': 'mix50', 'L': 'lowlevel'}; NATIVE = {'A': 'I0', 'B': 'I2', 'C': 'I3', 'M': 'I3', 'L': 'I4'}
LABEL = {'A': 'A screenshot only', 'B': 'B goal + history', 'C': 'C step instruction', 'M': 'M mix50', 'L': 'L goal + history + step'}
CANON = ['I0', 'I1', 'I2', 'I3']; CANON_NAME = {'I0': 'no text', 'I1': 'goal', 'I2': 'goal + history', 'I3': 'step instruction'}; ACTIONS = ['click', 'scroll', 'wait', 'type', 'open_app', 'back']
val = [json.loads(l) for l in (RR / 'lora/data/eval_validation.jsonl').read_text().splitlines()]; BY = {r['source_id']: r for r in val}; IDS = [r['source_id'] for r in val]
eps = np.array([r['episode_id'] for r in val]); ty = np.array([r['target']['action'] for r in val]); N = len(val); pct = lambda x: round(100 * float(x), 1)
u, inv = np.unique(eps, return_inverse=True); BI = np.random.default_rng(0).integers(0, len(u), (4000, len(u)))


def path(m, s, cell):
    if m in OLD:
        c = OLD[m]
        if cell == NATIVE[m]: return RR / 'lora/runs' / f'{c}_seed{s}' / 'predictions_validation.jsonl'
        for p in (X / 'predictions' / f'{c}_seed{s}' / cell / 'validation.jsonl', X / 'wrong_instruction/runs/wi_20261127a/predictions' / f'{c}_seed{s}' / cell / 'validation.jsonl',
                  HERE / 'format_shift/runs/fs_20261128a/predictions' / f'{c}_seed{s}' / cell / 'validation.jsonl'):
            if p.exists(): return p
        return None
    c = NEW[m]
    if cell == NATIVE[m]: return D / 'runs' / f'{c}_seed{s}' / 'predictions_validation.jsonl'
    p = D / 'evals' / RUN / 'predictions' / f'{c}_seed{s}' / cell / 'validation.jsonl'; return p if p.with_name('validation.meta.json').exists() else None


def parse(row):
    if isinstance(row.get('parsed'), dict): return row['parsed']
    try: return T.strict(row['raw_output'])
    except (ValueError, TypeError, KeyError): return None


CACHE = {}
def load(m, cell):
    """(rows[seed][step], parsed[seed][step]) or None if the cell was not run for this model"""
    if (m, cell) not in CACHE:
        out = []
        for s in SEEDS:
            p = path(m, s, cell)
            if p is None or not p.exists(): out = None; break
            rows = [json.loads(l) for l in p.read_text().splitlines()]; assert [r['source_id'] for r in rows] == IDS, f'order differs: {p}'; out.append((rows, [parse(r) for r in rows]))
        CACHE[(m, cell)] = out
    return CACHE[(m, cell)]


def correct(m, cell):
    L = load(m, cell)
    return None if L is None else np.array([[float(p is not None and T.score(p, BY[i]['target'])[1]) for p, i in zip(P, IDS)] for _, P in L])


def boot(d, mask=None):
    mask = np.ones(N, bool) if mask is None else mask
    if mask.sum() == 0: return [None, None, None]
    s = np.bincount(inv, d * mask, len(u)); n = np.bincount(inv, mask.astype(float), len(u)); b = s[BI].sum(1) / np.maximum(n[BI].sum(1), 1)
    return [pct((d * mask).sum() / mask.sum()), pct(np.quantile(b, .025)), pct(np.quantile(b, .975))]


def draws(d, mask=None):
    mask = np.ones(N, bool) if mask is None else mask; s = np.bincount(inv, d * mask, len(u)); n = np.bincount(inv, mask.astype(float), len(u)); return s[BI].sum(1) / np.maximum(n[BI].sum(1), 1)


def cell_stat(m, cell, mask=None):
    c = correct(m, cell)
    if c is None: return None
    mk = np.ones(N, bool) if mask is None else mask
    return {'accuracy': boot(c.mean(0), mask), 'per_seed': [pct(c[k][mk].mean()) for k in range(3)]}


def diff(m1, c1, m2, c2, mask=None):
    a, b = correct(m1, c1), correct(m2, c2)
    if a is None or b is None: return None
    mk = np.ones(N, bool) if mask is None else mask
    return {'difference': boot(a.mean(0) - b.mean(0), mask), 'per_seed': [pct((a[k] - b[k])[mk].mean()) for k in range(3)]}


MODELS = [m for m in 'ABCML' if load(m, NATIVE[m]) is not None]; R = {'eval_run': RUN, 'models_available': MODELS, 'n_steps': N, 'n_episodes': int(len(u))}
# ------------------------------------------------------------------ matrix
R['matrix'] = {LABEL[m]: {**{CANON_NAME[c]: cell_stat(m, c) for c in CANON}, 'native': dict(cell_stat(m, NATIVE[m]), cell=NATIVE[m])} for m in MODELS}
R['matrix_by_action'] = {LABEL[m]: {t: {'n': int((ty == t).sum()), **{CANON_NAME[c]: (cell_stat(m, c, ty == t) or {}).get('accuracy', [None])[0] for c in CANON}, 'native': cell_stat(m, NATIVE[m], ty == t)['accuracy'][0]} for t in ACTIONS} for m in MODELS}
extra = {'C': ['I0_Cm', 'I1_Cs'], 'B': ['I0_Bm', 'I1_Bm', 'IH_Bm'], 'M': ['I0_Cm'], 'L': ['I4_step_none', 'I4_goalhist_none']}
R['marker_cells'] = {LABEL[m]: {c: cell_stat(m, c) for c in cs if load(m, c) is not None} for m, cs in extra.items() if m in MODELS}
# ------------------------------------------------------------------ Q1 exposure: A (0%), M (50%), C (100%)
if all(m in MODELS for m in 'AMC'):
    q = {'native_with_instruction': {LABEL[m]: cell_stat(m, 'I3') for m in 'AMC'}, 'instruction_deleted': {LABEL[m]: cell_stat(m, 'I0') for m in 'AMC'}, 'instruction_set_to_none': {LABEL[m]: cell_stat(m, 'I0_Cm') for m in 'MC'},
         'dependency_gap (model minus A, both with no text)': {LABEL[m]: diff(m, 'I0', 'A', 'I0') for m in 'MC'}, 'M minus C, no text': diff('M', 'I0', 'C', 'I0'), 'M minus C, native': diff('M', 'I3', 'C', 'I3'), 'M minus A, step instruction given': diff('M', 'I3', 'A', 'I3'),
         'none marker minus deleted field': {LABEL[m]: diff(m, 'I0_Cm', m, 'I0') for m in 'MC'},
         'by_action: gap versus A with no text': {t: {'n': int((ty == t).sum()), **{LABEL[m]: diff(m, 'I0', 'A', 'I0', ty == t)['difference'] for m in 'MC'}} for t in ACTIONS},
         'by_action: native': {t: {LABEL[m]: cell_stat(m, 'I3', ty == t)['accuracy'][0] for m in 'AMC'} for t in ACTIONS}}
    a, mm, c = (correct(x, 'I0').mean(0) for x in 'AMC'); gm = draws(a - mm); gc = draws(a - c); ratio = gm / np.where(np.abs(gc) < 1e-9, np.nan, gc)
    q['share of C deficit that M retains (0 = like A, 1 = like C)'] = [round(float((a - mm).mean() / (a - c).mean()), 2), round(float(np.nanquantile(ratio, .025)), 2), round(float(np.nanquantile(ratio, .975)), 2)]
    R['Q1_exposure'] = q
# ------------------------------------------------------------------ Q2 capability profile over the four inputs every model was tested on
ms = [m for m in MODELS if all(load(m, c) is not None for c in CANON)]
acc = {m: {c: correct(m, c).mean(0) for c in CANON} for m in ms}; dr = {m: {c: draws(acc[m][c]) for c in CANON} for m in ms}
ceil_pt = {c: max(acc[m][c].mean() for m in ms) for c in CANON}; ceil_dr = {c: np.max([dr[m][c] for m in ms], 0) for c in CANON}   # ceiling recomputed inside every bootstrap draw
ci = lambda point, d: [pct(point), pct(np.quantile(d, .025)), pct(np.quantile(d, .975))]
prof = {}
for m in ms:
    reg_pt = {c: ceil_pt[c] - acc[m][c].mean() for c in CANON}; reg_dr = {c: ceil_dr[c] - dr[m][c] for c in CANON}
    prof[LABEL[m]] = {'native': cell_stat(m, NATIVE[m])['accuracy'], 'mean over the four inputs': ci(np.mean([acc[m][c].mean() for c in CANON]), np.mean([dr[m][c] for c in CANON], 0)),
                      'worst of the four inputs': ci(min(acc[m][c].mean() for c in CANON), np.min([dr[m][c] for c in CANON], 0)), 'worst input': CANON_NAME[min(CANON, key=lambda c: acc[m][c].mean())],
                      'regret by input (best model for that input minus this model)': {CANON_NAME[c]: ci(reg_pt[c], reg_dr[c]) for c in CANON},
                      'mean regret': ci(np.mean(list(reg_pt.values())), np.mean(list(reg_dr.values()), 0)), 'worst regret': ci(max(reg_pt.values()), np.max(list(reg_dr.values()), 0)),
                      'mean regret, inputs weighted 2:1:1:1 toward the native one': ci(np.average([reg_pt[c] for c in CANON], weights=[2 if c == NATIVE[m] else 1 for c in CANON]), np.average([reg_dr[c] for c in CANON], 0, weights=[2 if c == NATIVE[m] else 1 for c in CANON]))}
R['Q2_capability_profile'] = {'inputs': [CANON_NAME[c] for c in CANON], 'best_model_by_input': {CANON_NAME[c]: LABEL[max(ms, key=lambda m: acc[m][c].mean())] for c in CANON}, 'models': prof,
                              'recovery from another source (accuracy with it minus accuracy with no text)': {LABEL[m]: {'goal': diff(m, 'I1', m, 'I0'), 'goal + history': diff(m, 'I2', m, 'I0'), 'step instruction': diff(m, 'I3', m, 'I0')} for m in ms}}
if 'L' in MODELS:
    R['Q2_capability_profile']['L when one of its fields is removed'] = {'native (all three)': cell_stat('L', 'I4'), 'step instruction deleted (goal + history left)': diff('L', 'I2', 'L', 'I4'), 'step instruction set to none': diff('L', 'I4_step_none', 'L', 'I4'),
        'goal and history deleted (step left)': diff('L', 'I3', 'L', 'I4'), 'goal and history set to none': diff('L', 'I4_goalhist_none', 'L', 'I4'), 'L with goal + history versus B native': diff('L', 'I2', 'B', 'I2'), 'L with step only versus C native': diff('L', 'I3', 'C', 'I3'),
        'L with no text versus A': diff('L', 'I0', 'A', 'I0'), 'L with goal + history versus A with goal + history': diff('L', 'I2', 'A', 'I2')}
# ------------------------------------------------------------------ Q3 wrong instructions
def boot2(x, rec_ep, don_ep, mask=None, n=4000):
    x = np.asarray(x, float); m = np.ones(len(x), bool) if mask is None else np.asarray(mask, bool)
    if m.sum() == 0: return [None, None, None]
    ur, ir = np.unique(rec_ep, return_inverse=True); ud, idd = np.unique(don_ep, return_inverse=True); rng = np.random.default_rng(0)
    cr = rng.multinomial(len(ur), np.full(len(ur), 1 / len(ur)), n); cd = rng.multinomial(len(ud), np.full(len(ud), 1 / len(ud)), n); w = cr[:, ir] * cd[:, idd] * m; den = w.sum(1); ok = den > 0; b = (w[ok] * x).sum(1) / den[ok]
    return [pct(x[m].mean()), pct(np.quantile(b, .025)), pct(np.quantile(b, .975))]


def wrong(m, cell):
    L = load(m, cell)
    if L is None: return None
    don = [BY[r['donor_source_id']] for r in L[0][0]]; dty = np.array([d['target']['action'] for d in don]); dep = np.array([d['episode_id'] for d in don]); ind = collections.defaultdict(list)
    for rows, P in L:
        f = collections.defaultdict(list)
        for i, p in enumerate(P):
            Tt, Dt = val[i]['target'], don[i]['target']; a = p['action'] if p else None
            f['follows wrong action type'].append(a == Dt['action']); f['carries out the full wrong action'].append(bool(p) and Dt['action'] not in ('click', 'long_press') and T.score(p, Dt)[1])
            f['true action'].append(bool(p) and T.score(p, Tt)[1]); f['true action type'].append(a == Tt['action']); f['answers wait'].append(a == 'wait'); f['invalid'].append(p is None)
            f['other action type'].append(a is not None and a not in (Dt['action'], Tt['action'], 'wait'))
        for k, v in f.items(): ind[k].append(np.array(v, float))
    ind = {k: np.array(v) for k, v in ind.items()}; B2 = lambda k, mask=None: boot2(ind[k].mean(0), eps, dep, mask)
    notw = (dty != 'wait') & (ty != 'wait'); hasarg = np.isin(dty, ['scroll', 'type', 'open_app'])
    o = {'n': N, 'pairs with different action types': int((dty != ty).sum()), 'per_seed': {k: [pct(ind[k][s].mean()) for s in range(3)] for k in ('follows wrong action type', 'true action', 'answers wait')},
         'all pairs': {k: B2(k) for k in ('follows wrong action type', 'true action', 'true action type', 'answers wait', 'other action type', 'invalid')},
         'answers wait, when neither the wrong instruction nor the true action is wait': dict(n=int(notw.sum()), rate=B2('answers wait', notw)),
         'wrong instruction asks for a click (its target is not on this screen)': dict(n=int((dty == 'click').sum()), **{k: B2(k, dty == 'click') for k in ('follows wrong action type', 'answers wait', 'true action', 'other action type')}),
         'wrong instruction can be carried out on any screen (scroll, type, open app, back, wait)': dict(n=int((dty != 'click').sum()), **{k: B2(k, dty != 'click') for k in ('follows wrong action type', 'carries out the full wrong action', 'answers wait', 'true action')}),
         'wrong instruction has an argument (scroll direction, typed text, app name)': dict(n=int(hasarg.sum()), **{k: B2(k, hasarg) for k in ('follows wrong action type', 'carries out the full wrong action')},
                                                                                         full_given_type=pct(ind['carries out the full wrong action'][:, hasarg].sum() / max(ind['follows wrong action type'][:, hasarg].sum(), 1))),
         'by true action': {t: dict(n=int((ty == t).sum()), **{k: B2(k, ty == t)[0] for k in ('follows wrong action type', 'true action', 'answers wait')}) for t in ACTIONS}}
    return o, ind, dep, dty


def wait_rate(m, cell, mask=None):
    L = load(m, cell)
    if L is None: return None
    w = np.array([[float(bool(p) and p['action'] == 'wait') for p in P] for _, P in L]); return boot(w.mean(0), mask)


Q3 = {'cells': {}, 'paired': {}, 'wait_as_response': {}}; W = {}
for m, cell, name in (('A', 'I3_wrongstep_mismatched', 'A, wrong step instruction alone'), ('C', 'I3_wrongstep_mismatched', 'C, wrong step instruction alone'), ('M', 'I3_wrongstep_mismatched', 'M, wrong step instruction alone'),
                      ('L', 'I3_wrongstep_mismatched', 'L, wrong step instruction alone (goal and history deleted)'), ('L', 'I4_wrongstep_mismatched', 'L, wrong step instruction with the TRUE goal and history')):
    if m in MODELS and load(m, cell) is not None: W[(m, cell)] = wrong(m, cell); Q3['cells'][name] = W[(m, cell)][0]
def pair(k1, k2, key, mask=None): return boot2(W[k1][1][key].mean(0) - W[k2][1][key].mean(0), eps, W[k1][2], mask)
for nm, k1, k2 in (('M minus C', ('M', 'I3_wrongstep_mismatched'), ('C', 'I3_wrongstep_mismatched')), ('M minus A', ('M', 'I3_wrongstep_mismatched'), ('A', 'I3_wrongstep_mismatched')), ('C minus A', ('C', 'I3_wrongstep_mismatched'), ('A', 'I3_wrongstep_mismatched')),
                   ('L with true goal + history minus L without', ('L', 'I4_wrongstep_mismatched'), ('L', 'I3_wrongstep_mismatched')), ('L (wrong step alone) minus C', ('L', 'I3_wrongstep_mismatched'), ('C', 'I3_wrongstep_mismatched'))):
    if k1 in W and k2 in W:
        dc = W[k1][3] == 'click'
        Q3['paired'][nm] = {'follows wrong action type': pair(k1, k2, 'follows wrong action type'), 'true action': pair(k1, k2, 'true action'), 'answers wait': pair(k1, k2, 'answers wait'), 'answers wait, wrong click instructions': pair(k1, k2, 'answers wait', dc),
                            'carries out the full wrong action, any-screen instructions': pair(k1, k2, 'carries out the full wrong action', ~dc)}
nw = ty != 'wait'
for m in MODELS:
    wkey = (m, 'I4_wrongstep_mismatched' if m == 'L' else 'I3_wrongstep_mismatched'); o = {'true action is not wait: steps': int(nw.sum())}
    for nm, cell in (('true step instruction given', 'I4' if m == 'L' else 'I3'), ('no text', 'I0'), ('instruction set to none', 'I4_step_none' if m == 'L' else 'I0_Cm'), ('goal only', 'I1'), ('goal + history', 'I2')):
        o[nm] = wait_rate(m, cell, nw)
    if wkey in W:
        ind, dep, dty = W[wkey][1:]; o['wrong click instruction'] = boot2(ind['answers wait'].mean(0), eps, dep, nw & (dty == 'click')); o['wrong instruction of another kind (not wait)'] = boot2(ind['answers wait'].mean(0), eps, dep, nw & (dty != 'click') & (dty != 'wait'))
    Q3['wait_as_response'][LABEL[m]] = o
if ('L', 'I4_wrongstep_mismatched') in W:
    ind = W[('L', 'I4_wrongstep_mismatched')][1]; dep = W[('L', 'I4_wrongstep_mismatched')][2]; dty = W[('L', 'I4_wrongstep_mismatched')][3]; l2 = correct('L', 'I2').mean(0); ln = correct('L', 'I4_step_none').mean(0); ok2 = correct('L', 'I2').mean(0) >= 2 / 3
    Q3['L_conflict_with_true_goal_and_history'] = {
        'true action when the step instruction is wrong': boot2(ind['true action'].mean(0), eps, dep), 'true action when the step instruction is deleted (goal + history only)': boot(l2), 'true action when the step instruction is none': boot(ln),
        'wrong minus deleted (what the wrong instruction costs beyond having none)': boot2(ind['true action'].mean(0) - l2, eps, dep), 'wrong minus none marker': boot2(ind['true action'].mean(0) - ln, eps, dep),
        'steps the model gets right from goal + history alone (at least 2 of 3 seeds)': int(ok2.sum()),
        'on those steps: true action kept under the wrong instruction': boot2(ind['true action'].mean(0), eps, dep, ok2), 'on those steps: follows wrong action type': boot2(ind['follows wrong action type'].mean(0), eps, dep, ok2), 'on those steps: answers wait': boot2(ind['answers wait'].mean(0), eps, dep, ok2),
        'on those steps, wrong click instruction: true action kept': boot2(ind['true action'].mean(0), eps, dep, ok2 & (dty == 'click')), 'on those steps, wrong click instruction: answers wait': boot2(ind['answers wait'].mean(0), eps, dep, ok2 & (dty == 'click')),
        'on those steps, any-screen wrong instruction: true action kept': boot2(ind['true action'].mean(0), eps, dep, ok2 & (dty != 'click')), 'on those steps, any-screen wrong instruction: carries out the full wrong action': boot2(ind['carries out the full wrong action'].mean(0), eps, dep, ok2 & (dty != 'click'))}
R['Q3_wrong_instruction'] = Q3
# ------------------------------------------------------------------ Q4 pre-registered redundancy tests (h4_preregistration.md)
H = json.loads((HERE / 'h4_metrics.json').read_text())['validation_values']; mv = lambda k: np.array([np.nan if H[i][k] is None else float(H[i][k]) for i in IDS])
R2h, R3, R1 = mv('R2_high'), mv('R3'), mv('R1'); Q4 = {'version': 'h4-v1', 'tests': {}}
def contrast(m, cell, metric, base):
    c = correct(m, cell)
    if c is None: return None
    c = c.mean(0); hi = base & (metric == 1); lo = base & (metric == 0); dh, dl = draws(c, hi), draws(c, lo); d = dh - dl
    return {'n_high': int(hi.sum()), 'n_low': int(lo.sum()), 'accuracy_high': pct(c[hi].mean()) if hi.sum() else None, 'accuracy_low': pct(c[lo].mean()) if lo.sum() else None,
            'difference': [pct(c[hi].mean() - c[lo].mean()), pct(np.quantile(d, .025)), pct(np.quantile(d, .975))] if hi.sum() and lo.sum() else None}
def stratified(m, cell, metric):
    c = correct(m, cell)
    if c is None: return None
    c = c.mean(0); num = 0; den = 0; dd = 0
    for t in ACTIONS:
        hi = (ty == t) & (metric == 1); lo = (ty == t) & (metric == 0)
        if min(hi.sum(), lo.sum()) < 10: continue
        w = int((ty == t).sum()); num += w * (c[hi].mean() - c[lo].mean()); dd = dd + w * (draws(c, hi) - draws(c, lo)); den += w
    return [pct(num / den), pct(np.quantile(dd / den, .025)), pct(np.quantile(dd / den, .975))] if den else None
for m in MODELS:
    Q4['tests'][LABEL[m]] = {'T-click-R2 (goal given; clicks; instruction-goal overlap high minus low)': contrast(m, 'I1', R2h, ty == 'click'), 'T-click-R3 (goal given; clicks; goal+history predicts the type, yes minus no)': contrast(m, 'I1', R3, ty == 'click'),
                             'T-all-R3 (goal given; stratified by action type)': stratified(m, 'I1', R3), 'secondary, goal + history given: T-click-R2': contrast(m, 'I2', R2h, ty == 'click'), 'secondary, goal + history given: T-click-R3': contrast(m, 'I2', R3, ty == 'click'),
                             'secondary, goal + history given: T-all-R3': stratified(m, 'I2', R3), 'reference, own step instruction given: T-click-R2': contrast(m, 'I3', R2h, ty == 'click'), 'reference, no text: T-click-R2': contrast(m, 'I0', R2h, ty == 'click'),
                             'descriptive only, R1 (argument in goal) on typing and app-opening steps, goal given': contrast(m, 'I1', R1, np.isin(ty, ['type', 'open_app']))}
R['Q4_redundancy'] = Q4
# ------------------------------------------------------------------ further paired contrasts (added after the first look at the results; labelled as such in the reports)
EX = {}
for nm, a_, b_ in (('M minus A, goal given', ('M', 'I1'), ('A', 'I1')), ('M minus A, goal + history given', ('M', 'I2'), ('A', 'I2')), ('M minus B, goal + history given', ('M', 'I2'), ('B', 'I2')), ('M, instruction set to none minus A with no text', ('M', 'I0_Cm'), ('A', 'I0')),
                   ('L minus A, no text', ('L', 'I0'), ('A', 'I0')), ('L minus A, goal given', ('L', 'I1'), ('A', 'I1')), ('L minus A, goal + history given', ('L', 'I2'), ('A', 'I2')), ('L minus B, goal + history given', ('L', 'I2'), ('B', 'I2')), ('L minus C, no text', ('L', 'I0'), ('C', 'I0')),
                   ('L minus C, step instruction given', ('L', 'I3'), ('C', 'I3')), ('L native minus C native', ('L', 'I4'), ('C', 'I3')), ('L native minus M native', ('L', 'I4'), ('M', 'I3')), ('L, step set to none minus step deleted', ('L', 'I4_step_none'), ('L', 'I2')),
                   ('L, goal and history set to none minus deleted', ('L', 'I4_goalhist_none'), ('L', 'I3')), ('C minus A, goal given', ('C', 'I1'), ('A', 'I1')), ('B minus A, step instruction given', ('B', 'I3'), ('A', 'I3')), ('M minus B, step instruction given', ('M', 'I3'), ('B', 'I3'))):
    if a_[0] in MODELS and b_[0] in MODELS and load(*a_) is not None and load(*b_) is not None: EX[nm] = diff(a_[0], a_[1], b_[0], b_[1])
EX['by action: L minus A, goal + history given'] = {t: diff('L', 'I2', 'A', 'I2', ty == t)['difference'] for t in ACTIONS} if 'L' in MODELS else None
EX['by action: L minus B, goal + history given'] = {t: diff('L', 'I2', 'B', 'I2', ty == t)['difference'] for t in ACTIONS} if 'L' in MODELS else None
EX['by action: M minus A, goal given'] = {t: diff('M', 'I1', 'A', 'I1', ty == t)['difference'] for t in ACTIONS} if 'M' in MODELS else None
R['further_contrasts (post hoc)'] = EX
# difference-in-differences for H4 (post hoc, NOT pre-registered): gain from adding the goal, high-overlap clicks minus low-overlap clicks
def did(m, metric, base, c1='I1', c0='I0'):
    a_, b_ = correct(m, c1), correct(m, c0)
    if a_ is None or b_ is None: return None
    g = a_.mean(0) - b_.mean(0); hi = base & (metric == 1); lo = base & (metric == 0); d = draws(g, hi) - draws(g, lo)
    return {'gain_high': pct(g[hi].mean()), 'gain_low': pct(g[lo].mean()), 'difference_in_gain': [pct(g[hi].mean() - g[lo].mean()), pct(np.quantile(d, .025)), pct(np.quantile(d, .975))]}
R['Q4_redundancy']['post hoc, not pre-registered: gain from the goal (goal minus no text) on clicks, high minus low overlap (R2)'] = {LABEL[m]: did(m, R2h, ty == 'click') for m in MODELS}
R['Q4_redundancy']['post hoc, not pre-registered: gain from the goal on clicks, R3 yes minus no'] = {LABEL[m]: did(m, R3, ty == 'click') for m in MODELS}
# L conflict restricted to steps whose true action is not wait and that L solves from goal + history alone
if ('L', 'I4_wrongstep_mismatched') in W:
    ind, dep, dty = W[('L', 'I4_wrongstep_mismatched')][1:]; ok2 = (correct('L', 'I2').mean(0) >= 2 / 3) & (ty != 'wait'); o = {'steps': int(ok2.sum())}
    for nm, mk in (('all wrong instructions', ok2), ('wrong click instruction', ok2 & (dty == 'click')), ('wrong instruction that can be carried out on any screen, not wait', ok2 & (dty != 'click') & (dty != 'wait')), ('wrong instruction says wait', ok2 & (dty == 'wait'))):
        o[nm] = {'n': int(mk.sum()), **{k: boot2(ind[k].mean(0), eps, dep, mk) for k in ('true action', 'follows wrong action type', 'carries out the full wrong action', 'answers wait', 'other action type')}}
    R['Q3_wrong_instruction']['L_conflict, steps solved from goal + history alone, true action not wait'] = o
    i3 = W[('L', 'I3_wrongstep_mismatched')][1]; R['Q3_wrong_instruction']['L_conflict, same steps, wrong instruction WITHOUT goal and history'] = {k: boot2(i3[k].mean(0), eps, dep, ok2) for k in ('true action', 'follows wrong action type', 'answers wait')}
(HERE / 'ctx_results.json').write_text(json.dumps(R, indent=1, ensure_ascii=False))
# ------------------------------------------------------------------ console summary
print('models', MODELS)
for m in MODELS: print(f"{LABEL[m]:28s}", {k: (v['accuracy'][0] if v else None) for k, v in R['matrix'][LABEL[m]].items()})
for m, v in R['Q2_capability_profile']['models'].items(): print(f'{m:28s} mean4 {v["mean over the four inputs"]} worst {v["worst of the four inputs"]} ({v["worst input"]}) mean regret {v["mean regret"]} worst regret {v["worst regret"]}')
if 'Q1_exposure' in R:
    q = R['Q1_exposure']; print('Q1 gap vs A:', {k: v['difference'] for k, v in q['dependency_gap (model minus A, both with no text)'].items()}, '| share retained', q['share of C deficit that M retains (0 = like A, 1 = like C)'], '| M-C native', q['M minus C, native']['difference'])
for k, v in Q3['cells'].items(): print('Q3', k, {a: b[0] for a, b in v['all pairs'].items()}, '| wrong click -> wait', v['wrong instruction asks for a click (its target is not on this screen)']['answers wait'])
for k, v in Q3['paired'].items(): print('Q3 paired', k, v)
if 'L_conflict_with_true_goal_and_history' in Q3:
    for k, v in Q3['L_conflict_with_true_goal_and_history'].items(): print('  L:', k, v)
for m, v in Q3['wait_as_response'].items(): print('wait', m, {k: (x[0] if isinstance(x, list) else x) for k, x in v.items()})
for m, v in Q4['tests'].items(): print('Q4', m, {k.split(' (')[0]: (x['difference'] if isinstance(x, dict) else x) for k, x in v.items()})
