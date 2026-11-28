"""Learned versus inherent dependence, from the finished AndroidControl matrix (CPU, read-only). Writes decomposition.json.
Two kinds of contrast, kept apart:
  same checkpoint, different input  -> what the information is worth to that model (information dependence)
  same input, different training    -> what training changed (training-induced component); the prompt text is identical for both models"""
import json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parent; X = RR / 'cross_condition'
SEEDS = [20261125, 20261126, 20261127]; COND = {'A': 'screen', 'B': 'goal_history', 'C': 'step'}; NATIVE = {'A': 'I0', 'B': 'I2', 'C': 'I3'}
val = [json.loads(l) for l in (RR / 'lora/data/eval_validation.jsonl').read_text().splitlines()]; eps = np.array([r['episode_id'] for r in val]); ty = np.array([r['target']['action'] for r in val]); pct = lambda x: round(100 * float(x), 1)
norm = lambda s: ' '.join(s.casefold().split())


def arr(m, iid):
    out = []
    for s in SEEDS:
        p = X / 'predictions' / f'{COND[m]}_seed{s}' / iid / 'validation.jsonl'
        if not p.exists(): p = RR / 'lora/runs' / f'{COND[m]}_seed{s}' / 'predictions_validation.jsonl'
        out.append([float(json.loads(l)['step_correct']) for l in p.read_text().splitlines()])
    return np.array(out).mean(0)


def boot(v, mask, n=4000):
    v = np.asarray(v, float)[mask]; e = eps[mask]; u, inv = np.unique(e, return_inverse=True); s = np.bincount(inv, v, len(u)); c = np.bincount(inv, minlength=len(u)); b = np.random.default_rng(0).integers(0, len(u), (n, len(u)))
    m = s[b].sum(1) / np.maximum(c[b].sum(1), 1); return [pct(v.mean()), pct(np.quantile(m, .025)), pct(np.quantile(m, .975))]


M = {(m, i): arr(m, i) for m in 'ABC' for i in ('I0', 'I1', 'I2', 'I3')}; ACT = ['click', 'scroll', 'wait', 'type', 'open_app', 'back']; out = {'by_action': {}, 'matrix_metrics': {}, 'availability': {}}
for a in ['all'] + ACT:
    k = np.ones(len(val), bool) if a == 'all' else ty == a; o = {'n': int(k.sum()), 'interpretable': bool(k.sum() >= 30)}
    o['accuracy'] = {f'{m}/{i}': pct(M[(m, i)][k].mean()) for m in 'ABC' for i in ('I0', 'I1', 'I2', 'I3')}
    o['best_without_any_text (max over models, input I0)'] = max(o['accuracy'][f'{m}/I0'] for m in 'ABC'); o['best_with_goal_only'] = max(o['accuracy'][f'{m}/I1'] for m in 'ABC'); o['best_with_step_instruction'] = max(o['accuracy'][f'{m}/I3'] for m in 'ABC')
    # same input, different training (identical prompt text)
    o['training_induced'] = {'no text: C minus A': boot(M[('C', 'I0')] - M[('A', 'I0')], k), 'no text: B minus A': boot(M[('B', 'I0')] - M[('A', 'I0')], k), 'step instruction: C minus A (gain from training on it)': boot(M[('C', 'I3')] - M[('A', 'I3')], k),
                             'step instruction: C minus B': boot(M[('C', 'I3')] - M[('B', 'I3')], k), 'goal+history: B minus A (gain from training on it)': boot(M[('B', 'I2')] - M[('A', 'I2')], k), 'goal+history: C minus B': boot(M[('C', 'I2')] - M[('B', 'I2')], k),
                             'goal: C minus B': boot(M[('C', 'I1')] - M[('B', 'I1')], k)}
    # same checkpoint, different input
    o['information_value'] = {'A: step instruction minus none': boot(M[('A', 'I3')] - M[('A', 'I0')], k), 'A: goal minus none': boot(M[('A', 'I1')] - M[('A', 'I0')], k), 'C: step instruction minus none (deleted)': boot(M[('C', 'I3')] - M[('C', 'I0')], k),
                              'B: goal+history minus none (deleted)': boot(M[('B', 'I2')] - M[('B', 'I0')], k)}
    out['by_action'][a] = o
# matrix-level metrics in the style of earlier missing-modality work: average and worst case over test inputs; missing-at-test and added-at-test
G = {m: {i: pct(M[(m, i)].mean()) for i in ('I0', 'I1', 'I2', 'I3')} for m in 'ABC'}
for m in 'ABC':
    v = G[m]; nat = v[NATIVE[m]]; others = [v[i] for i in v if i != NATIVE[m]]
    out['matrix_metrics'][m] = {'native': nat, 'average_over_the_four_inputs': round(float(np.mean(list(v.values()))), 1), 'worst_case_over_the_four_inputs': min(v.values()), 'off_diagonal_mean': round(float(np.mean(others)), 1),
                                'with_no_text': v['I0'], 'with_step_instruction': v['I3'], 'retention_without_text_pct_of_native': round(100 * v['I0'] / nat, 1)}
out['matrix_metrics']['never_had_it_reference_without_text'] = G['A']['I0']; out['matrix_metrics']['below_never_had_it'] = {'B': boot(M[('B', 'I0')] - M[('A', 'I0')], np.ones(len(val), bool)), 'C': boot(M[('C', 'I0')] - M[('A', 'I0')], np.ones(len(val), bool))}
# what the text makes available (dataset property, not model behaviour)
kw = {'scroll': ('scroll', 'swipe'), 'back': ('back', 'previous'), 'wait': ('wait',), 'type': ('type', 'enter', 'input', 'search for', 'write'), 'open_app': ('open', 'launch'), 'click': ('click', 'tap', 'select', 'press', 'choose')}
for a in ACT:
    rs = [r for r in val if r['target']['action'] == a]; o = {'n': len(rs), 'step_instruction_has_action_keyword': sum(any(w in norm(r['step_instruction']) for w in kw[a]) for r in rs), 'goal_has_action_keyword': sum(any(w in norm(r['goal']) for w in kw[a]) for r in rs)}
    if a in ('type', 'open_app'): f = 'text' if a == 'type' else 'app_name'; o['argument_string_in_step_instruction'] = sum(norm(r['target'][f]) in norm(r['step_instruction']) for r in rs); o['argument_string_in_goal'] = sum(norm(r['target'][f]) in norm(r['goal']) for r in rs)
    if a == 'scroll': o['step_instruction_names_a_direction'] = sum(any(w in norm(r['step_instruction']).split() for w in ('up', 'down', 'left', 'right', 'upward', 'downward', 'upwards', 'downwards')) for r in rs)
    o['previous_action_identical'] = sum(bool(r['history']) and r['history'][-1] == r['target'] for r in rs); o['wait_step_instruction_same_as_previous_step'] = None
    out['availability'][a] = o
by_ep = {}
for r in val: by_ep.setdefault(r['episode_id'], {})[r['step_id']] = r
w = [r for r in val if r['target']['action'] == 'wait']; out['availability']['wait']['wait_step_instruction_same_as_previous_step'] = sum(r['step_id'] - 1 in by_ep[r['episode_id']] and norm(by_ep[r['episode_id']][r['step_id'] - 1]['step_instruction']) == norm(r['step_instruction']) for r in w)
tr = [json.loads(l)['target']['action'] for l in (RR / 'lora/data/train_subset.jsonl').read_text().splitlines()]; out['training_label_share'] = {a: pct(np.mean([t == a for t in tr])) for a in ACT}
(HERE / 'decomposition.json').write_text(json.dumps(out, indent=1))
for a, o in out['by_action'].items(): print(a, o['n'], '| C-A no text', o['training_induced']['no text: C minus A'], '| B-A no text', o['training_induced']['no text: B minus A'], '| C-A instr', o['training_induced']['step instruction: C minus A (gain from training on it)'], '| A instr value', o['information_value']['A: step instruction minus none'], '| best no text', o['best_without_any_text (max over models, input I0)'])
print(json.dumps(out['matrix_metrics'])); print(json.dumps(out['availability'])); print(out['training_label_share'])
