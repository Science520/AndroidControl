"""H4 redundancy metrics, defined from the raw dataset only (no model output is read here). Version h4-v1, written 28 Nov 2026
while the mix50/lowlevel training runs were still in progress, i.e. before any new checkpoint existed.
Development data (to fix thresholds and look at variation): the 4,000-step training subset and the 600 probe-labelled training
steps. Test data: the 690 validation steps; only metric values and bin counts are computed for them here.
  R1 arg_in_goal        type / open_app steps: the typed text / app name (normalised) is a substring of the goal
  R2 instr_goal_overlap all steps: share of the step instruction's content tokens that also occur in the goal
  R3 goalhist_predicts  all steps: a text-only classifier trained on the training subset predicts the true action type from goal + history
  R4 history_repeat     steps with history: the target action type equals the previous action's type
Writes h4_metrics.json."""
import collections, json, math, pathlib, re
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parent; norm = lambda s: ' '.join(s.casefold().split())
STOP = set('a an the to of in on at for and or with from by is are be this that it its as into your my you i me we our up down out all then now so want would like need please app application screen page button icon option tab'.split())
VERB = set('click tap press open launch scroll swipe type enter input write select choose go navigate wait long hold back return search view see check'.split())
words = lambda s: re.findall(r'[a-z0-9]+', s.casefold()); content = lambda s: [w for w in words(s) if w not in STOP and w not in VERB and len(w) > 1]
def toks(s):
    w = words(s); return w + [a + '_' + b for a, b in zip(w, w[1:])]
def hist_text(r): return [f"h{len(r['history']) - i}_{a['action']}" for i, a in enumerate(r['history'])] or ['h_none']
def feats(r): return toks(r['goal']) + hist_text(r)
load = lambda f: [json.loads(l) for l in (RR / 'lora/data' / f).read_text().splitlines()]
train, probe, val = load('train_subset.jsonl'), load('eval_probe_labelled.jsonl'), load('eval_validation.jsonl')
def r1(r):
    t = r['target']; k = {'type': 'text', 'open_app': 'app_name'}.get(t['action']); v = norm(t.get(k, '')) if k else ''
    return None if not v else int(v in norm(r['goal']))
def r2(r):
    c = content(r['step_instruction']); g = set(words(r['goal'])); return None if not c else sum(w in g for w in c) / len(c)
def r4(r): return None if not r['history'] else int(r['history'][-1]['action'] == r['target']['action'])
def fit(rows):
    y = [r['target']['action'] for r in rows]; cls = sorted(set(y)); prior = {c: math.log(y.count(c) / len(y)) for c in cls}; cnt = {c: collections.Counter() for c in cls}; vocab = set()
    for r, c in zip(rows, y): f = feats(r); cnt[c].update(f); vocab.update(f)
    tot = {c: sum(cnt[c].values()) for c in cls}; V = len(vocab)
    return lambda r: max(cls, key=lambda c: prior[c] + sum(math.log((cnt[c][w] + .1) / (tot[c] + .1 * V)) for w in feats(r) if w in vocab))
clf = fit(train); r3 = lambda r: int(clf(r) == r['target']['action'])
# R3 on the training subset itself must be cross-validated (5 folds by episode); validation and probe rows are scored by the full-train classifier
def r3_cv(rows):
    import hashlib
    fold = [int(hashlib.sha256(r['episode_id'].encode()).hexdigest(), 16) % 5 for r in rows]; out = [0] * len(rows)
    for f in range(5):
        c = fit([r for r, k in zip(rows, fold) if k != f])
        for i, (r, k) in enumerate(zip(rows, fold)):
            if k == f: out[i] = int(c(r) == r['target']['action'])
    return out
dev_r2 = [x for x in map(r2, train) if x is not None]; R2_CUT = float(np.median(dev_r2))   # threshold fixed on development data
def table(rows, r3v):
    o = {}
    for t in ('click', 'scroll', 'type', 'open_app', 'wait', 'back'):
        idx = [i for i, r in enumerate(rows) if r['target']['action'] == t]
        if not idx: continue
        a = [r1(rows[i]) for i in idx]; b = [r2(rows[i]) for i in idx]; d = [r4(rows[i]) for i in idx]
        o[t] = {'n': len(idx), 'R1 defined / =1 / =0': [sum(x is not None for x in a), sum(x == 1 for x in a), sum(x == 0 for x in a)], 'R2 defined / high / low': [sum(x is not None for x in b), sum(x is not None and x > R2_CUT for x in b), sum(x is not None and x <= R2_CUT for x in b)],
                'R3 =1 / =0': [sum(r3v[i] for i in idx), sum(1 - r3v[i] for i in idx)], 'R4 defined / =1': [sum(x is not None for x in d), sum(x == 1 for x in d)]}
    return o
out = {'version': 'h4-v1', 'R2_threshold_median_on_training_subset': R2_CUT, 'development': {'training_subset_4000': table(train, r3_cv(train)), 'probe_labelled_600': table(probe, [r3(r) for r in probe])},
       'validation_bin_counts_only': table(val, [r3(r) for r in val]),
       'validation_values': {r['source_id']: {'action': r['target']['action'], 'R1': r1(r), 'R2': r2(r), 'R2_high': None if r2(r) is None else int(r2(r) > R2_CUT), 'R3': r3(r), 'R4': r4(r)} for r in val}}
(HERE / 'h4_metrics.json').write_text(json.dumps(out, indent=1))
print('R2 threshold', R2_CUT)
for k in ('development', ):
    for n, t in out[k].items(): print(n, json.dumps(t))
print('validation', json.dumps(out['validation_bin_counts_only']))
