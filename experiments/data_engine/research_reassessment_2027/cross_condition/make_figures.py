"""Static figures for the cross-condition report (matplotlib). usage: make_figures.py [RESULTS_JSON] [OUT_DIR]
Palette: the dataviz reference palette. Categorical slots 1-3 (blue, orange, aqua: the three slots documented to pass the all-pairs
colour-vision checks) identify models A, B, C; sequential = one blue ramp; diverging = blue / grey / red. Every figure has a table twin
in cross_condition_results.csv or the Markdown reports, and identity is never carried by colour alone (direct labels everywhere)."""
import json, pathlib, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
HERE = pathlib.Path(__file__).resolve().parent; R = json.loads((HERE / (sys.argv[1] if len(sys.argv) > 1 else 'cross_condition_results.json')).read_text())
OUT = HERE / (sys.argv[2] if len(sys.argv) > 2 else 'cross_condition_visualizations'); OUT.mkdir(exist_ok=True)
INK, INK2, GRID, SURF = '#191919', '#666666', '#e6e6e6', '#ffffff'; SER = {'A': '#257de0', 'B': '#f47230', 'C': '#00b894'}; GREY = '#9c9c9c'
SEQ = LinearSegmentedColormap.from_list('seq', ['#f4f8fe', '#cce3fd', '#84b9f3', '#338ced', '#1b64be', '#0e3d7e']); DIV = LinearSegmentedColormap.from_list('div', ['#1b64be', '#84b9f3', '#efefef', '#f3a5a5', '#dc3c3d'])
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.edgecolor': GRID, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2, 'text.color': INK, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': False, 'figure.facecolor': SURF, 'axes.facecolor': SURF, 'savefig.facecolor': SURF, 'axes.titlesize': 11, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left'})
NAME = {'A': 'A  trained on screenshot only', 'B': 'B  trained on goal + history', 'C': 'C  trained on step instruction'}
LAB = {'I0': 'Screenshot only', 'I1': 'Goal', 'I2': 'Goal + history', 'I3': 'Step instruction', 'I0_Bm': "Goal and history set to 'none'", 'I1_Bm': "History set to 'none'", 'IH_Bm': "Goal set to 'none', history kept", 'I0_Cm': "Instruction set to 'none'",
       'I1_Cs': 'Goal in the instruction slot', 'I0_swap': 'Native text, wrong screenshot', 'I2_swap': 'Native text, wrong screenshot', 'I3_swap': 'Native text, wrong screenshot'}
cell = lambda m, i, ev='validation': R['cells'].get(f'{m}/{i}/{ev}')


def save(fig, name):
    fig.savefig(OUT / f'{name}.png', dpi=200, bbox_inches='tight'); fig.savefig(OUT / f'{name}.svg', bbox_inches='tight'); plt.close(fig); print('saved', name)


# 1. training x inference matrix (canonical inputs): a labelled grid, one sequential hue
fig, ax = plt.subplots(figsize=(7.6, 3.5)); cols = ['I0', 'I1', 'I2', 'I3']; grid = [[(cell(m, i) or {}).get('step_accuracy_seed_mean_ci', [None])[0] for i in cols] for m in 'ABC']
ax.imshow([[v if v is not None else float('nan') for v in row] for row in grid], cmap=SEQ, vmin=0, vmax=100, aspect='auto')
for y, m in enumerate('ABC'):
    for x, i in enumerate(cols):
        c = cell(m, i)
        if not c: continue
        v, lo, hi = c['step_accuracy_seed_mean_ci']; role = c['role'].split(',')[0].split(' (')[0]; dark = v > 55
        ax.text(x, y - .12, f'{v:.1f}', ha='center', va='center', fontsize=15, fontweight='bold', color='white' if dark else INK)
        ax.text(x, y + .2, f'{lo:.0f}–{hi:.0f}', ha='center', va='center', fontsize=8.5, color='white' if dark else INK2); ax.text(x, y + .38, role, ha='center', va='center', fontsize=8, color='white' if dark else INK2)
ax.set_xticks(range(4), [LAB[i] for i in cols]); ax.set_yticks(range(3), [NAME[m] for m in 'ABC']); ax.xaxis.tick_top(); ax.tick_params(length=0)
for s in ax.spines.values(): s.set_visible(False)
ax.set_xticks([x - .5 for x in range(1, 4)], minor=True); ax.set_yticks([y - .5 for y in range(1, 3)], minor=True); ax.grid(which='minor', color=SURF, linewidth=2); ax.tick_params(which='minor', length=0)
fig.suptitle('Step accuracy (%) by training input (rows) and inference input (columns)', x=0.01, ha='left', fontsize=11, fontweight='bold', y=1.08)
fig.text(0.01, -0.04, '690 validation steps, mean of 3 seeds; small numbers are the 95% interval over 137 episodes.', fontsize=8.5, color=INK2); save(fig, '1_training_by_inference_matrix')

# 2. within-model: every inference condition with its interval; native emphasised
ORDER = {'A': ['I0', 'I1', 'I2', 'I3', 'I0_swap'], 'B': ['I2', 'I1_Bm', 'I1', 'IH_Bm', 'I0_Bm', 'I0', 'I3', 'I2_swap'], 'C': ['I3', 'I2', 'I1', 'I1_Cs', 'I0_Cm', 'I0', 'I3_swap']}
fig, axes = plt.subplots(3, 1, figsize=(7.6, 7.6), sharex=True, gridspec_kw={'height_ratios': [len(ORDER[m]) for m in 'ABC'], 'hspace': .32})
for ax, m in zip(axes, 'ABC'):
    rows = [(i, cell(m, i)) for i in ORDER[m] if cell(m, i)]
    for y, (i, c) in enumerate(rows):
        v, lo, hi = c['step_accuracy_seed_mean_ci']; nat = c['role'] == 'native'
        ax.plot([lo, hi], [y, y], color=SER[m] if nat else GREY, linewidth=2, solid_capstyle='round'); ax.plot([v], [y], 'o', markersize=8 if nat else 7, color=SER[m] if nat else GREY, markeredgecolor=SURF, markeredgewidth=2)
        ax.text(hi + 1.5, y, f'{v:.1f}', va='center', fontsize=9, color=INK, fontweight='bold' if nat else 'normal')
    ax.set_yticks(range(len(rows)), [f"{LAB[i]}  ·  {c['role'].split(' (')[0]}" for i, c in rows], fontsize=8.5); ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_title(NAME[m], color=INK)
    ax.xaxis.grid(True, color=GRID, linewidth=1); ax.set_axisbelow(True); ax.tick_params(length=0); ax.spines['left'].set_visible(False)
axes[-1].set_xlabel('Step accuracy (%), mean of 3 seeds, 95% interval over episodes'); save(fig, '2_within_model_conditions')

# 3. per-action paired change (diverging): rows = contrasts, columns = action types
CON = [('C: native - instruction removed (marker)', 'C loses its instruction'), ('C: native - goal+history substitute', 'C: instruction replaced by goal + history'), ('B: native - everything removed (marker)', 'B loses goal and history'),
       ('B: native - history removed (marker)', 'B loses history only'), ('B: native - goal removed, history kept (marker)', 'B loses goal only'), ('A: native - image swapped', 'A sees the wrong screenshot'), ('C: native - image swapped', 'C sees the wrong screenshot')]
ACT = ['click', 'scroll', 'wait', 'type', 'open_app', 'back']; rows = [(k, lab) for k, lab in CON if k in R['per_action_contrasts']]
if rows:
    fig, ax = plt.subplots(figsize=(7.6, .55 * len(rows) + 1.3)); M = [[R['per_action_contrasts'][k].get(a, {}).get('step_diff_ci', [float('nan')])[0] for a in ACT] for k, _ in rows]
    ax.imshow(M, cmap=DIV, vmin=-100, vmax=100, aspect='auto')
    for y, (k, _) in enumerate(rows):
        for x, a in enumerate(ACT):
            d = R['per_action_contrasts'][k].get(a)
            if d: v = d['step_diff_ci'][0]; ax.text(x, y, ('0' if round(v) == 0 else f'{-v:+.0f}') + ('' if d['interpretable'] else '*'), ha='center', va='center', fontsize=10, color='white' if abs(v) > 60 else INK)
    sup = {a: R['per_action_contrasts'][rows[0][0]].get(a, {}).get('support', 0) for a in ACT}
    ax.set_xticks(range(len(ACT)), [f'{a}\n(n={sup[a]})' for a in ACT]); ax.set_yticks(range(len(rows)), [lab for _, lab in rows]); ax.xaxis.tick_top(); ax.tick_params(length=0)
    for s in ax.spines.values(): s.set_visible(False)
    ax.set_xticks([x - .5 for x in range(1, len(ACT))], minor=True); ax.set_yticks([y - .5 for y in range(1, len(rows))], minor=True); ax.grid(which='minor', color=SURF, linewidth=2); ax.tick_params(which='minor', length=0)
    fig.suptitle('Change in step accuracy (points) by action type when an input is removed or replaced', x=0.01, ha='left', fontsize=11, fontweight='bold', y=1.04)
    fig.text(0.01, 0.0, 'Negative = accuracy lost (red). Same checkpoint, same steps, mean of 3 seeds. * fewer than 30 steps: not interpreted.', fontsize=8.5, color=INK2); save(fig, '3_per_action_change')

# 4. substitution recovery for C, by action
key = 'C: goal+history for instruction'; items = [('all steps', R['recovery'].get(key))] + [(a, R['recovery'].get(f'{key} | {a}')) for a in ACT]; items = [(a, r) for a, r in items if r and r['recovery_fraction'] is not None]
if items:
    fig, ax = plt.subplots(figsize=(7.6, .5 * len(items) + 1.2))
    for y, (a, r) in enumerate(items):
        f = 100 * r['recovery_fraction']; lo, hi = (100 * r['ci95'][0], 100 * r['ci95'][1]); thin = r['n'] < 30
        ax.barh(y, f, height=.5, color=GREY if thin else SER['C'], zorder=2); ax.plot([lo, hi], [y, y], color=INK, linewidth=1.2, zorder=3)
        ax.text(max(hi, f) + 2, y, f"{f:.0f}%  ({r['floor']:.0f} → {r['substitute']:.0f} of {r['native']:.0f})", va='center', fontsize=9)
    ax.set_yticks(range(len(items)), [f"{a} (n={r['n']})" for a, r in items]); ax.invert_yaxis(); ax.axvline(0, color=INK2, linewidth=1); ax.axvline(100, color=GRID, linewidth=1); ax.set_xlim(min(-10, min(100 * r['ci95'][0] for _, r in items) - 5), 150)
    ax.xaxis.grid(True, color=GRID, linewidth=1); ax.set_axisbelow(True); ax.tick_params(length=0); ax.spines['left'].set_visible(False)
    ax.set_title('How much of the lost accuracy goal + history gives back to the step-instruction model'); ax.set_xlabel('Recovery (%) = (goal + history − no instruction) / (step instruction − no instruction); line = 95% interval')
    save(fig, '4_substitution_recovery_by_action')

# 5. probe categories vs VLM sensitivity
PC = [('sensitivity: C drop when instruction removed', 'C loses\nits instruction', 'C'), ('sensitivity: C drop when instruction replaced by goal+history', 'C: instruction replaced\nby goal + history', 'C'),
      ('sensitivity: B drop when goal and history removed', 'B loses goal\nand history', 'B'), ('sensitivity: B drop when history removed', 'B loses\nhistory only', 'B')]
PC = [p for p in PC if p[0] in R['probe_cells']]; CELLN = {'screen_alone': 'Screen alone', 'needs_goal': 'Needs goal', 'needs_history_given_goal': 'Needs history', 'needs_step_instruction': 'Needs step instruction', 'unresolved_by_probe': 'Unresolved'}
if PC:
    fig, axes = plt.subplots(1, len(PC), figsize=(3.1 * len(PC), 3.4), sharey=True)
    for ax, (k, lab, m) in zip(axes if len(PC) > 1 else [axes], PC):
        for y, c in enumerate(CELLN):
            v, lo, hi = R['probe_cells'][k]['by_cell'][c]['drop']; foc = c == R['probe_cells'][k]['focus_cell']
            ax.plot([lo, hi], [y, y], color=SER[m] if foc else GREY, linewidth=2, solid_capstyle='round'); ax.plot([v], [y], 'o', markersize=8, color=SER[m] if foc else GREY, markeredgecolor=SURF, markeredgewidth=2); ax.text(hi + 2, y, f'{v:.0f}', va='center', fontsize=9)
        ax.set_title(lab, fontsize=9.5); ax.set_yticks(range(5), list(CELLN.values())); ax.set_ylim(4.5, -0.5); ax.axvline(0, color=INK2, linewidth=1); ax.xaxis.grid(True, color=GRID, linewidth=1); ax.set_axisbelow(True); ax.tick_params(length=0); ax.spines['left'].set_visible(False); ax.set_xlim(-15, 105)
    fig.supxlabel('Accuracy lost (points), 600 probe-labelled steps, 120 per category; coloured = the category the probe would predict to differ', fontsize=8.5, color=INK2, y=-0.04); save(fig, '5_probe_category_sensitivity')

# 6. per-episode change
EP = [('C: native - instruction removed (marker)', 'C loses its instruction', 'C'), ('C: native - goal+history substitute', 'C: instruction replaced by goal + history', 'C'), ('B: native - everything removed (marker)', 'B loses goal and history', 'B')]
EP = [e for e in EP if e[0] in R['episode_level'].get('per_episode', {})]
if EP:
    fig, axes = plt.subplots(1, len(EP), figsize=(3.6 * len(EP), 2.9), sharey=True)
    for ax, (k, lab, m) in zip(axes if len(EP) > 1 else [axes], EP):
        v = [100 * x for x in R['episode_level']['per_episode'][k].values()]; ax.hist(v, bins=[-50 + 12.5 * i for i in range(13)], color=SER[m], rwidth=.92, zorder=2); ax.axvline(0, color=INK2, linewidth=1)
        ax.set_title(lab, fontsize=9.5); ax.yaxis.grid(True, color=GRID, linewidth=1); ax.set_axisbelow(True); ax.tick_params(length=0); ax.set_xlabel('Accuracy lost in the episode (points)')
    (axes[0] if len(EP) > 1 else axes).set_ylabel('Episodes (of 137)'); save(fig, '6_per_episode_change')
