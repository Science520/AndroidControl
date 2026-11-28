"""Exploratory, NOT pre-registered (CPU, existing predictions only): per action type, relate
(H1) how much the training field determines the action to the learned deficit when that field is missing, and
(H4) how redundant the goal is with the step instruction to how much the goal recovers for a step-instruction-trained model.
Writes h1_h4_exploratory.json."""
import json, pathlib
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parent; X = RR / 'cross_condition'; SEEDS = [20261125, 20261126, 20261127]
val = [json.loads(l) for l in (RR / 'lora/data/eval_validation.jsonl').read_text().splitlines()]; eps = np.array([r['episode_id'] for r in val]); ty = np.array([r['target']['action'] for r in val])
det = json.loads((HERE / 'determinacy_audit.json').read_text())['AndroidControl']
def sc(c, cell):
    o = []
    for s in SEEDS:
        p = X / 'predictions' / f'{c}_seed{s}' / cell / 'validation.jsonl'
        if not p.exists(): p = RR / 'lora/runs' / f'{c}_seed{s}' / 'predictions_validation.jsonl'
        o.append([float(json.loads(l)['step_correct']) for l in open(p)])
    return np.array(o).mean(0)
NATIVE = {'screen': 'I0', 'goal_history': 'I2', 'step': 'I3'}
S = {(c, cell): sc(c, cell) for c in NATIVE for cell in ('I0', 'I1', 'I2', 'I3')}
u, inv = np.unique(eps, return_inverse=True); B = np.random.default_rng(0).integers(0, len(u), (4000, len(u)))
def boot(d, mask):
    s = np.bincount(inv, d * mask, len(u)); n = np.bincount(inv, mask.astype(float), len(u)); m = s[B].sum(1) / np.maximum(n[B].sum(1), 1)
    return [round(100 * float((d * mask).sum() / mask.sum()), 1), round(100 * float(np.quantile(m, .025)), 1), round(100 * float(np.quantile(m, .975)), 1)]
out = {'note': 'exploratory; six action types; not pre-registered', 'by_action_type': {}}
for t in ('click', 'scroll', 'wait', 'type', 'open_app', 'back'):
    m = ty == t
    if m.sum() < 10: continue
    f = det['fields']
    out['by_action_type'][t] = {'n': int(m.sum()),
        'determinacy_pct (type from text alone)': {'step instruction': f['step instruction']['by_action_type_accuracy'].get(t), 'goal + history': f['goal + history']['by_action_type_accuracy'].get(t), 'goal': f['goal']['by_action_type_accuracy'].get(t)},
        'accuracy': {f'{k[0]}@{k[1]}': round(100 * float(v[m].mean()), 1) for k, v in S.items()},
        'H1 learned deficit, C minus A, no text': boot(S[('step', 'I0')] - S[('screen', 'I0')], m), 'H1 learned deficit, B minus A, no text': boot(S[('goal_history', 'I0')] - S[('screen', 'I0')], m),
        'H1 loss when own field removed, C': boot(S[('step', 'I3')] - S[('step', 'I0')], m), 'H1 loss when own fields removed, B': boot(S[('goal_history', 'I2')] - S[('goal_history', 'I0')], m),
        'H4 goal given to C: gain over no text': boot(S[('step', 'I1')] - S[('step', 'I0')], m), 'H4 goal given to C: share of native recovered': None,
        'H4 goal given to A: gain over no text': boot(S[('screen', 'I1')] - S[('screen', 'I0')], m), 'H4 step instruction given to B: change vs native': boot(S[('goal_history', 'I3')] - S[('goal_history', 'I2')], m),
        'H4 C given goal minus A given goal': boot(S[('step', 'I1')] - S[('screen', 'I1')], m)}
    d = out['by_action_type'][t]; nat, none, sub = (float(S[('step', k)][m].mean()) for k in ('I3', 'I0', 'I1')); d['H4 goal given to C: share of native recovered'] = round(100 * (sub - none) / (nat - none), 1) if nat - none > .05 else None
arg = det['argument_availability']; out['argument_in_goal_pct'] = {k: v['argument_in_goal_pct'] for k, v in arg.items()}
# rank agreement across the six types (descriptive only; n = 6)
def rank(x): return np.argsort(np.argsort(x))
T = list(out['by_action_type']); spear = lambda a, b: round(float(np.corrcoef(rank(np.array(a)), rank(np.array(b)))[0, 1]), 2)
out['rank_correlations_n6'] = {
  'H1: step-instruction determinacy vs C learned deficit (A minus C at no text)': spear([out['by_action_type'][t]['determinacy_pct (type from text alone)']['step instruction'] for t in T], [-out['by_action_type'][t]['H1 learned deficit, C minus A, no text'][0] for t in T]),
  'H1: goal+history determinacy vs B learned deficit': spear([out['by_action_type'][t]['determinacy_pct (type from text alone)']['goal + history'] for t in T], [-out['by_action_type'][t]['H1 learned deficit, B minus A, no text'][0] for t in T]),
  'H4: goal determinacy vs goal gain for C': spear([out['by_action_type'][t]['determinacy_pct (type from text alone)']['goal'] for t in T], [out['by_action_type'][t]['H4 goal given to C: gain over no text'][0] for t in T])}
(HERE / 'h1_h4_exploratory.json').write_text(json.dumps(out, indent=1))
for t, d in out['by_action_type'].items():
    print('\n##', t, d['n'], d['determinacy_pct (type from text alone)']); print('  ', d['accuracy'])
    for k, v in d.items():
        if k.startswith('H'): print('  ', k, v)
print(out['rank_correlations_n6'], out['argument_in_goal_pct'])
