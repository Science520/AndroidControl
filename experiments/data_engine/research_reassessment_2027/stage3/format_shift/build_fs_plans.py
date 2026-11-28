import hashlib, json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parents[1]; ROOT = RR.parents[2]; RUN = sys.argv[1]; SEEDS = [20261125, 20261126, 20261127]; sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
PY = str(ROOT / 'experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python'); ENV = {'PYTHONPATH': str(ROOT / 'experiments/gui_factory/learning-20261117-v2/deps'), 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2', 'TOKENIZERS_PARALLELISM': 'false'}
frozen = {f: sha(HERE / f) for f in ('fs_eval.py', 'fs_interventions.py', '../../cross_condition/interventions.py')}; CELLS = {'step': ['C_rename', 'C_reorder', 'C_altfield'], 'goal_history': ['B_rename', 'B_reorder', 'B_altfield']}
def write(tag, gp, jobs, extra, timeout):
    d = HERE / 'runs' / (RUN + tag); d.mkdir(parents=True, exist_ok=True); (d / 'plan.json').write_text(json.dumps({'run_id': RUN + tag, 'out_root': f'runs/{RUN + tag}', 'frozen_sha256': frozen, 'jobs': jobs, **extra}, indent=1))
    (d / 'spec.json').write_text(json.dumps({'sample_seconds': 30, 'jobs': [{'name': n, 'gpu_index': g, 'argv': [PY, '-u', str((HERE / 'fs_eval.py').relative_to(ROOT)), str((d / 'plan.json').relative_to(ROOT)), n], 'env': ENV, 'cwd': str(ROOT), 'memory_gib': 40, 'timeout_seconds': timeout} for g, ns in enumerate(gp) for n in ns]}, indent=1))
sj = {f'smoke_{c}_seed{s}': {'checkpoint': f'{c}_seed{s}', 'cells': CELLS[c]} for c in CELLS for s in SEEDS[:2]}; write('_smoke', [[n] for n in sj], sj, {'limit_ids': 'smoke_ids.json', 'first': 40}, 1800)
jobs = {f'{c}_seed{s}': {'checkpoint': f'{c}_seed{s}', 'cells': CELLS[c]} for c in CELLS for s in SEEDS}; names = sorted(jobs); gp = [[names[0], names[4]], [names[1], names[5]], [names[2]], [names[3]]]
# six equal jobs on four GPUs: split the two leftover jobs' cells is not possible per process, so GPUs 2 and 3 take one job each plus half of nothing; rebalance by cells instead
jobs = {}; gp = [[], [], [], []]; k = 0
for c in CELLS:
    for s in SEEDS:
        for half, cells in (('a', CELLS[c][:2]), ('b', CELLS[c][2:])):
            n = f'{c}_seed{s}_{half}'; jobs[n] = {'checkpoint': f'{c}_seed{s}', 'cells': cells}
order = sorted(jobs, key=lambda n: (-len(jobs[n]['cells']), n)); load = [0] * 4
for n in order:
    g = load.index(min(load)); gp[g].append(n); load[g] += 690 * len(jobs[n]['cells']) + 60
write('', gp, jobs, {}, 7200); print('cells', sum(len(j['cells']) for j in jobs.values()), 'generations', 690 * sum(len(j['cells']) for j in jobs.values()), 'per GPU', load); print(json.dumps(frozen))
