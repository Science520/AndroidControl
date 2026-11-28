"""Plans and lease specs for the wrong-context run (CPU). usage: build_wi_plans.py RUN_ID"""
import json, pathlib, sys, hashlib
HERE = pathlib.Path(__file__).resolve().parent; X = HERE.parent; RR = X.parent; ROOT = RR.parents[2]; sys.path.insert(0, str(HERE)); import wrong_interventions as W
RUN = sys.argv[1]; SEEDS = [20261125, 20261126, 20261127]; sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
PY = str(ROOT / 'experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python')
ENV = {'PYTHONPATH': str(ROOT / 'experiments/gui_factory/learning-20261117-v2/deps'), 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2', 'TOKENIZERS_PARALLELISM': 'false'}
frozen = {f: sha(HERE / f) for f in ['wrong_eval.py', 'wrong_interventions.py', '../interventions.py', 'pairing_step_instruction_random.json', 'pairing_step_instruction_mismatched.json', 'pairing_goal_random.json', 'pairing_goal_mismatched.json']}
cells = lambda c: [x for x, _ in W.DESIGN[c]]


def write(tag, jobs_by_gpu, jobs, extra, timeout):
    d = HERE / 'runs' / (RUN + tag); d.mkdir(parents=True, exist_ok=True); plan = {'run_id': RUN + tag, 'out_root': f'runs/{RUN + tag}', 'frozen_sha256': frozen, 'jobs': jobs, **extra}; (d / 'plan.json').write_text(json.dumps(plan, indent=1))
    spec = {'sample_seconds': 30, 'jobs': [{'name': n, 'gpu_index': g, 'argv': [PY, '-u', str((HERE / 'wrong_eval.py').relative_to(ROOT)), str((d / 'plan.json').relative_to(ROOT)), n], 'env': ENV, 'cwd': str(ROOT), 'memory_gib': 40, 'timeout_seconds': timeout}
                                           for g, names in enumerate(jobs_by_gpu) for n in names]}
    (d / 'spec.json').write_text(json.dumps(spec, indent=1)); return d


# smoke: seed-1 checkpoints run every cell of their design on the first 40 smoke ids; a seed-2 checkpoint fills the fourth GPU
sj = {f'smoke_{c}_seed{s}': {'checkpoint': f'{c}_seed{s}', 'cells': cells(c)} for c, s in (('screen', SEEDS[0]), ('goal_history', SEEDS[0]), ('step', SEEDS[0]), ('step', SEEDS[1]))}
write('_smoke', [[n] for n in sj], sj, {'limit_ids': 'smoke_ids.json', 'first': 40}, 1800)
jobs = {f'{c}_seed{s}': {'checkpoint': f'{c}_seed{s}', 'cells': cells(c)} for c in W.DESIGN for s in SEEDS}; cost = {n: 690 * len(j['cells']) for n, j in jobs.items()}; gp = [[], [], [], []]; load = [0] * 4
for n in sorted(cost, key=lambda n: (-cost[n], n)):
    g = load.index(min(load)); gp[g].append(n); load[g] += cost[n] + 60
write('', gp, jobs, {}, 10800)
print('cells', sum(len(j['cells']) for j in jobs.values()), 'generations', sum(cost.values()), 'per GPU', load, gp); print(json.dumps(frozen, indent=1))
