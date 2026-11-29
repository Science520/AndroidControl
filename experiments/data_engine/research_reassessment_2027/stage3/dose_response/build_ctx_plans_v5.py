"""Lease specifications for the stage-3 training and evaluation under the v5 selective per-GPU lease (CPU; launches nothing).
Jobs are not pinned to GPUs: the controller gives each job a GPU when it is ready and returns the GPU to the ECHO holder
when nothing is ready for it. Evaluation jobs depend on their training job. usage: build_ctx_plans_v5.py RUN_ID [conditions...]"""
import hashlib, json, pathlib, sys
import ctx_common as C
HERE = C.HERE; ROOT = C.RR.parents[2]; RUN = sys.argv[1]; CONDS = sys.argv[2:] or ['mix50', 'lowlevel']; SEEDS = [20261125, 20261126, 20261127]; sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
PY = str(ROOT / 'experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python')
ENV = {'PYTHONPATH': str(ROOT / 'experiments/gui_factory/learning-20261117-v2/deps') + ':' + str(HERE), 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2', 'TOKENIZERS_PARALLELISM': 'false'}
rel = lambda p: str(pathlib.Path(p).relative_to(ROOT)); frozen = {f: sha(HERE / f) for f in ('ctx_common.py', 'ctx_eval.py', 'train_ctx.py', 'data/manifest.json', '../../cross_condition/interventions.py', '../../lora/train_masked.py')}
d = HERE / 'evals' / RUN; d.mkdir(parents=True, exist_ok=False); jobs = {}; train, evals, smoke = [], [], []
mode = lambda c: 'lowlevel' if c == 'lowlevel' else 'mix'
for c in CONDS:
    smoke.append({'name': f'smoke_{c}_seed{SEEDS[0]}', 'argv': [PY, '-u', rel(HERE / 'train_ctx.py'), '--ctx', c, '--mode', 'smoke', '--seed', str(SEEDS[0]), '--out', rel(HERE / 'runs' / f'smoke_{c}')], 'env': ENV, 'cwd': str(ROOT), 'memory_gib': 40, 'timeout_seconds': 1500})
for c in CONDS:
    for s in SEEDS:
        train.append({'name': f'train_{c}_seed{s}', 'argv': [PY, '-u', rel(HERE / 'train_ctx.py'), '--ctx', c, '--mode', 'run', '--seed', str(s), '--out', rel(HERE / 'runs' / f'{c}_seed{s}')], 'env': ENV, 'cwd': str(ROOT), 'memory_gib': 40, 'timeout_seconds': 16200})
        cells = C.DESIGN[mode(c)]; half = (len(cells) + 1) // 2
        for tag, part in (('a', cells[:half]), ('b', cells[half:])):
            n = f'eval_{c}_seed{s}_{tag}'; jobs[n] = {'checkpoint': f'{c}_seed{s}', 'cells': part}
            evals.append({'name': n, 'argv': [PY, '-u', rel(HERE / 'ctx_eval.py'), rel(d / 'plan.json'), n], 'env': ENV, 'cwd': str(ROOT), 'memory_gib': 40, 'timeout_seconds': 16200, 'after': [f'train_{c}_seed{s}']})
(d / 'plan.json').write_text(json.dumps({'run_id': RUN, 'protocol_version': 'ctx-v1.1', 'out_root': f'evals/{RUN}', 'frozen_sha256': frozen, 'pairing_sha256': sha(C.RR / 'cross_condition/wrong_instruction/pairing_step_instruction_mismatched.json'), 'wait_minutes': 5, 'jobs': jobs}, indent=1))
common = {'allowed_gpu_indices': [0, 1, 2, 3], 'sample_seconds': 5}
(d / 'smoke_spec.json').write_text(json.dumps({**common, 'max_parallel': 2, 'lease_timeout_seconds': 3600, 'jobs': smoke}, indent=1))
(d / 'spec.json').write_text(json.dumps({**common, 'max_parallel': 4, 'lease_timeout_seconds': 57600, 'jobs': train + evals}, indent=1))   # training jobs first: they take priority for a free GPU
cells = sum(len(j['cells']) for j in jobs.values()); print('training runs', len(train), 'evaluation jobs', len(evals), 'cells', cells, 'generations', 690 * cells); print(json.dumps(frozen, indent=1))
