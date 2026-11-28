"""How much does each TEXT field, on its own, determine the target action? (CPU; no model of ours, no screenshots.)
A unigram + bigram naive-Bayes classifier predicts the action type (and the full non-pointer action) from one field's text, with
5-fold cross-validation grouped by episode, on each dataset's 4,000-step training subset. This is a dataset property, measured
before and independently of any fine-tuning result. Writes determinacy_audit.json."""
import collections, hashlib, json, math, pathlib, re
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parent; GO = RR.parent / 'second_dataset/gui_odyssey/train/data'
dumps = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':')); norm = lambda s: ' '.join(s.casefold().split())
def toks(s):
    w = re.findall(r'[a-z0-9]+', s.casefold()); return w + [a + '_' + b for a, b in zip(w, w[1:])]
def hist_text(r): return ' '.join(f"h{len(r['history']) - i}_{a['action']}" + (f" h{len(r['history']) - i}_{a['action']}_{a.get('direction', '')}" if a['action'] == 'scroll' else '') for i, a in enumerate(r['history'])) or 'h_none'
FIELDS = {'goal': lambda r: r['goal'], 'history (previous action types)': hist_text, 'goal + history': lambda r: r['goal'] + ' ' + hist_text(r), 'step instruction': lambda r: r['step_instruction'],
          'goal + history + step instruction': lambda r: r['goal'] + ' ' + hist_text(r) + ' ' + ' '.join('s_' + t for t in toks(r['step_instruction']))}
def label_type(r): return r['target']['action']
def label_full(r):  # full action for non-pointer actions; type only for pointer actions (coordinates cannot come from text)
    t = r['target']; return t['action'] if t['action'] in ('click', 'long_press') else dumps(t)
def nb_cv(texts, labels, groups, folds=5):
    y = np.array(labels); fold = np.array([int(hashlib.sha256(g.encode()).hexdigest(), 16) % folds for g in groups]); ok = np.zeros(len(y), bool)
    for f in range(folds):
        tr = fold != f; cls = sorted(set(y[tr])); prior = {c: math.log((y[tr] == c).mean()) for c in cls}; cnt = {c: collections.Counter() for c in cls}; vocab = set()
        for t, c in zip(np.array(texts, object)[tr], y[tr]): cnt[c].update(t); vocab.update(t)
        tot = {c: sum(cnt[c].values()) for c in cls}; V = len(vocab)
        for i in np.where(~tr)[0]:
            best = max(cls, key=lambda c: prior[c] + sum(math.log((cnt[c][w] + .1) / (tot[c] + .1 * V)) for w in texts[i] if w in vocab)); ok[i] = best == y[i]
    return ok
out = {}
for ds, path in (('AndroidControl', RR / 'lora/data/train_subset.jsonl'), ('GUIOdyssey', GO / 'train_subset.jsonl')):
    R = [json.loads(l) for l in path.read_text().splitlines()]; g = [r['episode_id'] for r in R]; ty = np.array([label_type(r) for r in R]); o = {'steps': len(R), 'majority_type_share': round(100 * max(collections.Counter(ty).values()) / len(R), 1), 'fields': {}}
    nonp = np.array([r['target']['action'] not in ('click', 'long_press') for r in R])
    for name, fn in FIELDS.items():
        tx = [toks(fn(r)) if name != 'goal + history + step instruction' else toks(r['goal']) + hist_text(r).split() + ['s_' + t for t in toks(r['step_instruction'])] for r in R]
        if name == 'history (previous action types)': tx = [hist_text(r).split() for r in R]
        a = nb_cv(tx, [label_type(r) for r in R], g); b = nb_cv(tx, [label_full(r) for r in R], g)
        o['fields'][name] = {'action_type_accuracy_from_text_alone': round(100 * a.mean(), 1), 'type_accuracy_excluding_clicks': round(100 * a[nonp].mean(), 1), 'full_non_pointer_action_from_text_alone': round(100 * b[nonp].mean(), 1),
                             'by_action_type_accuracy': {t: round(100 * a[ty == t].mean(), 1) for t, n in collections.Counter(ty).most_common() if n >= 30}}
    arg = {}
    for act, key in (('type', 'text'), ('open_app', 'app_name')):
        rs = [r for r in R if r['target']['action'] == act and r['target'][key].strip()]
        if rs: arg[act] = {'n': len(rs), 'argument_in_step_instruction_pct': round(100 * np.mean([norm(r['target'][key]) in norm(r['step_instruction']) for r in rs]), 1), 'argument_in_goal_pct': round(100 * np.mean([norm(r['target'][key]) in norm(r['goal']) for r in rs]), 1)}
    o['argument_availability'] = arg; o['previous_action_identical_pct'] = round(100 * np.mean([bool(r['history']) and r['history'][-1] == r['target'] for r in R]), 1); out[ds] = o
(HERE / 'determinacy_audit.json').write_text(json.dumps(out, indent=1))
for ds, o in out.items():
    print('\n##', ds, 'majority', o['majority_type_share'], 'repeat prev', o['previous_action_identical_pct'], o['argument_availability'])
    for f, v in o['fields'].items(): print('  ', f, '| type', v['action_type_accuracy_from_text_alone'], '| type excl. clicks', v['type_accuracy_excluding_clicks'], '| full non-pointer', v['full_non_pointer_action_from_text_alone'], '|', v['by_action_type_accuracy'])
