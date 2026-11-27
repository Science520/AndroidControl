"""Deterministic smoke sample and job plans (CPU). Writes smoke_ids.json, plan_smoke.json, plan_full.json and the lease specs."""
import collections, hashlib, json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parent; ROOT = RR.parents[2]
SEEDS = [20261125, 20261126, 20261127]; PY = str(ROOT / 'experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python')
ENV = {'PYTHONPATH': str(ROOT / 'experiments/gui_factory/learning-20261117-v2/deps'), 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2', 'TOKENIZERS_PARALLELISM': 'false'}
val = [json.loads(l) for l in (RR / 'lora/data/eval_validation.jsonl').read_text().splitlines()]
QUOTA = {'click': 39, 'scroll': 20, 'type': 15, 'open_app': 15, 'back': 15, 'wait': 15, 'long_press': 1, 'home': 0}
by = collections.defaultdict(list)
for r in sorted(val, key=lambda r: hashlib.sha256(('smoke:' + r['source_id']).encode()).hexdigest()): by[r['target']['action']].append(r['source_id'])
pick = {t: v[:QUOTA[t]] for t, v in by.items()}; order = {r['source_id']: i for i, r in enumerate(val)}
# interleave types so that the first 40 ids also cover every type
inter = []; 
for k in range(max(map(len, pick.values()))):
    for t in ('click', 'scroll', 'type', 'open_app', 'back', 'wait', 'long_press'):
        if k < len(pick.get(t, [])): inter.append(pick[t][k])
assert json.loads((HERE / 'smoke_ids.json').read_text()) == inter; print('smoke sample', len(inter), {t: len(v) for t, v in pick.items()}, 'first 40:', dict(collections.Counter(next(r['target']['action'] for r in val if r['source_id'] == i) for i in inter[:40])))
NEW = {'screen': {'T3': [('I1', 'validation'), ('I2', 'validation'), ('I3', 'validation')]},
       'goal_history': {'T1': [('I0_Bm', 'validation'), ('I1_Bm', 'validation'), ('I0', 'validation'), ('I1', 'validation')], 'T2': [('I0_Bm', 'probe_labelled'), ('I1_Bm', 'probe_labelled')], 'T3': [('IH_Bm', 'validation'), ('I3', 'validation')]},
       'step': {'T1': [('I0_Cm', 'validation'), ('I0', 'validation'), ('I2', 'validation'), ('I1', 'validation')], 'T2': [('I0_Cm', 'probe_labelled'), ('I2', 'probe_labelled')], 'T3': [('I1_Cs', 'validation')]}}
NATIVE = {'screen': 'I0', 'goal_history': 'I2', 'step': 'I3'}; N = {'validation': 690, 'probe_labelled': 600}


def spec(plan_path, jobs_by_gpu, timeout):
    return {'sample_seconds': 30, 'jobs': [{'name': n, 'gpu_index': g, 'argv': [PY, '-u', str((HERE / 'cross_eval.py').relative_to(ROOT)), str(plan_path.relative_to(ROOT)), n], 'env': ENV, 'cwd': str(ROOT), 'memory_gib': 40, 'timeout_seconds': timeout}
                                           for g, names in enumerate(jobs_by_gpu) for n in names]}


# ---- smoke: every checkpoint regenerates its NATIVE cell on the 120-step sample; seed-1 checkpoints run every new cell on the first 40
jobs = {}
for c in NATIVE:
    for s in SEEDS:
        cells = [{'inference': NATIVE[c], 'eval': 'validation', 'limit_ids': 'smoke_ids.json'}]
        if s == SEEDS[0]: cells += [{'inference': i, 'eval': 'validation', 'limit_ids': 'smoke_ids.json', 'first': 40} for i in dict.fromkeys(i for t in NEW[c].values() for i, _ in t)]
        jobs[f'smoke_{c}_seed{s}'] = {'checkpoint': f'{c}_seed{s}', 'cells': cells}
assert json.loads((HERE / 'plan_smoke.json').read_text())['jobs'] == jobs
cost = {n: sum(120 if not x.get('first') else x['first'] for x in j['cells']) for n, j in jobs.items()}; gp = [[], [], [], []]; load = [0] * 4
for n in sorted(cost, key=lambda n: -cost[n]):
    g = load.index(min(load)); gp[g].append(n); load[g] += cost[n] + 40
print('smoke generations per GPU', load)
# ---- full: optional native regeneration (argv[1] == 'regen'), tiers in priority order, greedy balance inside each tier
regen = len(sys.argv) > 1 and sys.argv[1] == 'regen'; jobs = {}; tiers = collections.defaultdict(list)
for c in NATIVE:
    for s in SEEDS:
        if regen:
            jobs[f'T0_{c}_seed{s}'] = {'checkpoint': f'{c}_seed{s}', 'cells': [{'inference': NATIVE[c], 'eval': 'validation'}] + ([{'inference': NATIVE[c], 'eval': 'probe_labelled'}] if c != 'screen' else [])}; tiers['T0'].append(f'T0_{c}_seed{s}')
        for t, cells in NEW[c].items():
            jobs[f'{t}_{c}_seed{s}'] = {'checkpoint': f'{c}_seed{s}', 'cells': [{'inference': i, 'eval': e} for i, e in cells]}; tiers[t].append(f'{t}_{c}_seed{s}')
        jobs[f'T4_{c}_seed{s}'] = {'checkpoint': f'{c}_seed{s}', 'cells': [{'inference': NATIVE[c], 'eval': 'validation', 'image_swap': True}]}; tiers['T4'].append(f'T4_{c}_seed{s}')
cost = {n: sum(N[x['eval']] for x in j['cells']) for n, j in jobs.items()}; gp = [[], [], [], []]; load = [0] * 4
for t in sorted(tiers):
    for n in sorted(tiers[t], key=lambda n: -cost[n]):
        g = load.index(min(load)); gp[g].append(n); load[g] += cost[n] + 40
(HERE / 'plan_full.json').write_text(json.dumps({'out_root': 'predictions', 'native_regenerated': regen, 'jobs': jobs}, indent=1))
(HERE / 'spec_full.json').write_text(json.dumps(spec(HERE / 'plan_full.json', gp, 10800), indent=1))
print('full: jobs', len(jobs), 'cells', sum(len(j['cells']) for j in jobs.values()), 'generations', sum(cost.values()), 'per GPU', load, 'est hours per GPU at 1.3 s', [round(x * 1.3 / 3600, 2) for x in load]); print(gp)
