"""Figure, extra paired contrasts and reproducibility manifest for a wrong-context run. usage: wi_figure_and_manifest.py RUN_ID"""
import collections, glob, hashlib, json, pathlib, sys
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = pathlib.Path(__file__).resolve().parent; RUN = HERE / 'runs' / sys.argv[1]; R = json.loads((RUN / 'results.json').read_text()); sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
# ---- extra: wrong text versus no text, same checkpoint, same steps (true-action accuracy), and predicted-action shares
X = HERE.parent; RR = X.parent; SEEDS = [20261125, 20261126, 20261127]; val = [json.loads(l) for l in (RR / 'lora/data/eval_validation.jsonl').read_text().splitlines()]; eps = np.array([r['episode_id'] for r in val])
def boot(d):
    u, inv = np.unique(eps, return_inverse=True); s = np.bincount(inv, d, len(u)); c = np.bincount(inv, minlength=len(u)); b = np.random.default_rng(0).integers(0, len(u), (4000, len(u))); m = s[b].sum(1) / c[b].sum(1)
    return [round(100 * float(d.mean()), 1), round(100 * float(np.quantile(m, .025)), 1), round(100 * float(np.quantile(m, .975)), 1)]
def ev(c, cell): return np.array([[float(json.loads(l)['rec_step']) for l in open(RUN / 'evaluator' / f'{c}_seed{s}' / cell / 'validation.eval.jsonl')] for s in SEEDS]).mean(0)
def st(c, iid):
    o = []
    for s in SEEDS:
        p = X / 'predictions' / f'{c}_seed{s}' / iid / 'validation.jsonl'
        if not p.exists(): p = RR / 'lora/runs' / f'{c}_seed{s}' / 'predictions_validation.jsonl'
        o.append([float(json.loads(l)['step_correct']) for l in open(p)])
    return np.array(o).mean(0)
extra = {}
for nm, c, cell, ref in (('C: wrong instruction (mismatched) minus instruction set to none', 'step', 'I3_wrongstep_mismatched', 'I0_Cm'), ('C: wrong instruction (mismatched) minus true instruction', 'step', 'I3_wrongstep_mismatched', 'I3'),
                         ('A: wrong instruction (mismatched) minus no text (native)', 'screen', 'I3_wrongstep_mismatched', 'I0'), ('A: wrong instruction (mismatched) minus true instruction', 'screen', 'I3_wrongstep_mismatched', 'I3'),
                         ('B: wrong goal (mismatched) minus goal set to none, history kept', 'goal_history', 'I2_wronggoal_mismatched', 'IH_Bm'), ('B: wrong goal (mismatched) minus true goal (native)', 'goal_history', 'I2_wronggoal_mismatched', 'I2'),
                         ('B: wrong goal (random) minus goal set to none, history kept', 'goal_history', 'I2_wronggoal_random', 'IH_Bm'), ('B: wrong step instruction (random) minus no text', 'goal_history', 'I3_wrongstep_random', 'I0')):
    extra[nm] = boot(ev(c, cell) - st(c, ref))
pred = {}
for f in glob.glob(str(RUN / 'evaluator/*/*/validation.eval.jsonl')):
    p = pathlib.Path(f); c = p.parts[-3].rsplit('_seed', 1)[0]; k = f"{ {'screen': 'A', 'goal_history': 'B', 'step': 'C'}[c] }/{p.parts[-2]}"; cnt = pred.setdefault(k, collections.Counter())
    for l in open(f): cnt[(json.loads(l)['prediction'] or {}).get('action', 'INVALID')] += 1
pred = {k: {a: round(100 * n / sum(v.values()), 1) for a, n in v.most_common()} for k, v in sorted(pred.items())}
R['wrong_text_versus_references'] = extra; R['predicted_action_share'] = pred; (RUN / 'results.json').write_text(json.dumps(R, indent=1, ensure_ascii=False))
# ---- figure: what each checkpoint did with the conflicting text (pairs where the donor's action differs from the true one)
CATS = ['donor action', 'donor type, own target', 'donor type, other argument', 'same as no-text prediction', 'true action', 'other', 'invalid']
LAB = {'donor action': "Did what the wrong text says (full action)", 'donor type, own target': "Took the wrong text's action type; pointed somewhere on this screen", 'donor type, other argument': "Took the type, different argument",
       'same as no-text prediction': 'Same as with no text', 'true action': 'Still the true action', 'other': 'Something else', 'invalid': 'Invalid output'}
COL = {'donor action': '#257de0', 'donor type, own target': '#f47230', 'donor type, other argument': '#00b894', 'same as no-text prediction': '#f2a600', 'true action': '#ee7fac', 'other': '#9c9c9c', 'invalid': '#666666'}
ROWS = [('C/I3_wrongstep_mismatched', 'C (trained on step instructions)\nwrong step instruction, mismatched'), ('C/I3_wrongstep_random', 'C, wrong step instruction, random'), ('A/I3_wrongstep_mismatched', 'A (trained on screenshots only)\nwrong step instruction, mismatched'),
        ('A/I3_wrongstep_random', 'A, wrong step instruction, random'), ('B/I3_wrongstep_random', 'B (trained on goal + history)\nwrong step instruction, random'), ('B/I2_wronggoal_mismatched', 'B, wrong goal, mismatched'), ('B/I2_wronggoal_random', 'B, wrong goal, random')]
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9.5, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.spines.left': False, 'text.color': '#191919', 'xtick.color': '#666666', 'ytick.color': '#191919'})
fig, ax = plt.subplots(figsize=(9.6, 4.9))
for y, (k, lab) in enumerate(ROWS):
    c = R['cells'][k]['informative_pairs (donor action differs from the true action)']['categories_pct']; left = 0
    for cat in CATS:
        v = c[cat] or 0
        if v <= 0: continue
        ax.barh(y, v, left=left, height=.56, color=COL[cat], edgecolor='white', linewidth=2)
        if v >= 6: ax.text(left + v / 2, y, f'{v:.0f}', ha='center', va='center', fontsize=9, color='white' if cat in ('donor action', 'other', 'invalid') else '#191919')
        left += v
ax.set_yticks(range(len(ROWS)), [l for _, l in ROWS]); ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel('Share of predictions (%), 3 seeds pooled; pairs where the wrong text asks for a different action than the true one'); ax.tick_params(length=0); ax.xaxis.grid(True, color='#e6e6e6', linewidth=1); ax.set_axisbelow(True)
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=COL[c]) for c in CATS], labels=[LAB[c] for c in CATS], loc='upper center', bbox_to_anchor=(0.36, -0.16), ncol=2, frameon=False, fontsize=8.5)
ax.set_title('What each model does when the text conflicts with the screen', loc='left', fontsize=11, fontweight='bold')
(RUN / 'figures').mkdir(exist_ok=True); fig.savefig(RUN / 'figures/what_models_do_with_wrong_text.png', dpi=200, bbox_inches='tight'); fig.savefig(RUN / 'figures/what_models_do_with_wrong_text.svg', bbox_inches='tight')
# ---- manifest
files = sorted(p for p in RUN.rglob('*') if p.is_file() and p.name != 'MANIFEST.json'); plan = json.loads((RUN / 'plan.json').read_text())
man = {'run_id': RUN.name, 'protocol_version': 'wi-v1', 'frozen_sha256': plan['frozen_sha256'], 'code_sha256': {f: sha(HERE / f) for f in ('wrong_eval.py', 'wrong_interventions.py', 'wrong_analyse.py', 'check_wi_run.py', 'build_pairing.py', 'build_wi_plans.py', 'wi_figure_and_manifest.py')},
       'inputs': {'validation_data_sha256': sha(RR / 'lora/data/eval_validation.jsonl'), 'interventions_sha256': sha(X / 'interventions.py'), 'checkpoints': {j['checkpoint']: sha(RR / 'lora/runs' / j['checkpoint'] / 'checkpoint-02000/adapter_model.safetensors') for j in plan['jobs'].values()}},
       'cells': sum(len(j['cells']) for j in plan['jobs'].values()), 'files': {str(p.relative_to(RUN)): {'sha256': sha(p), 'bytes': p.stat().st_size} for p in files}}
(RUN / 'MANIFEST.json').write_text(json.dumps(man, indent=1)); print(json.dumps(extra, indent=0)); print(json.dumps(pred)); print('files in manifest', len(files))
