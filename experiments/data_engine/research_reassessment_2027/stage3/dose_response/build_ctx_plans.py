"""Lease spec for the proposed stage-3 training and evaluation (CPU; launches nothing). usage: build_ctx_plans.py RUN_ID [conditions...]"""
import hashlib, json, pathlib, sys
import ctx_common as C
HERE = C.HERE; ROOT = C.RR.parents[2]; RUN = sys.argv[1]; CONDS = sys.argv[2:] or ['mix50', 'lowlevel']; SEEDS = [20261125, 20261126, 20261127]; sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
PY = str(ROOT / 'experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python'); ENV = {'PYTHONPATH': str(ROOT / 'experiments/gui_factory/learning-20261117-v2/deps'), 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2', 'TOKENIZERS_PARALLELISM': 'false'}
rel = lambda p: str(pathlib.Path(p).relative_to(ROOT)); frozen = {f: sha(HERE / f) for f in ('ctx_common.py', 'ctx_eval.py', 'train_ctx.py', 'data/manifest.json', '../../cross_condition/interventions.py', '../../lora/train_masked.py')}
d = HERE / 'evals' / RUN; d.mkdir(parents=True, exist_ok=True); jobs = {}; spec = []
def train(c, s, g, smoke=False):
    n = f"{'smoke' if smoke else 'train'}_{c}_seed{s}"; out = HERE / 'runs' / (f'smoke_{c}' if smoke else f'{c}_seed{s}')
    spec.append({'name': n, 'gpu_index': g, 'argv': [PY, '-u', rel(HERE / 'train_ctx.py'), '--ctx', c, '--mode', 'smoke' if smoke else 'run', '--seed', str(s), '--out', rel(out)], 'env': {**ENV, 'PYTHONPATH': ENV['PYTHONPATH'] + ':' + str(HERE)}, 'cwd': str(ROOT), 'memory_gib': 40, 'timeout_seconds': 1500 if smoke else 16200})
def ev(c, s, g, cells, tag):
    n = f'eval_{c}_seed{s}_{tag}'; jobs[n] = {'checkpoint': f'{c}_seed{s}', 'cells': cells}
    spec.append({'name': n, 'gpu_index': g, 'argv': [PY, '-u', rel(HERE / 'ctx_eval.py'), rel(d / 'plan.json'), n], 'env': {**ENV, 'PYTHONPATH': ENV['PYTHONPATH'] + ':' + str(HERE)}, 'cwd': str(ROOT), 'memory_gib': 40, 'timeout_seconds': 16200})
runs = [(c, s) for c in CONDS for s in SEEDS]; mode = lambda c: 'lowlevel' if c == 'lowlevel' else 'mix'
for g, c in enumerate(CONDS[:4]): train(c, SEEDS[0], g, smoke=True)                      # 2-update smoke of each new condition first
gpu_of = {}; order = [[] for _ in range(4)]
for k, (c, s) in enumerate(runs): g = k % 4; gpu_of[(c, s)] = g; train(c, s, g)          # training, round-robin over the four GPUs
load = [sum(1 for v in gpu_of.values() if v == g) * 8000 for g in range(4)]              # rough balance for evaluation jobs
for (c, s) in runs:
    cells = C.DESIGN[mode(c)]; half = (len(cells) + 1) // 2
    for tag, part in (('a', cells[:half]), ('b', cells[half:])):
        g = load.index(min(load)); ev(c, s, g, part, tag); load[g] += 690 * len(part)
(d / 'plan.json').write_text(json.dumps({'run_id': RUN, 'out_root': f'evals/{RUN}', 'frozen_sha256': frozen, 'pairing_sha256': sha(C.RR / 'cross_condition/wrong_instruction/pairing_step_instruction_mismatched.json'), 'wait_minutes': 240, 'jobs': jobs}, indent=1))
smoke = [j for j in spec if j['name'].startswith('smoke_')]; spec = [j for j in spec if not j['name'].startswith('smoke_')]   # the smoke test runs in its own short lease
(d / 'smoke_spec.json').write_text(json.dumps({'sample_seconds': 30, 'jobs': smoke}, indent=1))
(d / 'spec.json').write_text(json.dumps({'sample_seconds': 30, 'jobs': spec}, indent=1))
gens = 690 * sum(len(j['cells']) for j in jobs.values()); print('training runs', len(runs), 'evaluation cells', sum(len(j['cells']) for j in jobs.values()), 'generations', gens)
for g in range(4): print('GPU', g, [j['name'] for j in spec if j['gpu_index'] == g])
