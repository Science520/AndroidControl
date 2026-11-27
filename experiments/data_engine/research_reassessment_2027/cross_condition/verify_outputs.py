"""Verify every expected cross-condition output (CPU, read-only). Writes output_verification.json."""
import collections, hashlib, json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parent; ROOT = RR.parents[2]; sys.path.insert(0, str(HERE)); import interventions as IV, image_swap
sha = lambda p: hashlib.file_digest(open(p, 'rb'), 'sha256').hexdigest()
plan = json.loads((HERE / 'plan_full.json').read_text()); N = {'validation': 690, 'probe_labelled': 600}
DATA = {ev: [json.loads(l) for l in (RR / 'lora/data' / fn).read_text().splitlines()] for ev, fn in (('validation', 'eval_validation.jsonl'), ('probe_labelled', 'eval_probe_labelled.jsonl'))}
don = image_swap.donors(DATA['validation']); out = {'cells': {}, 'problems': []}
L = ROOT / 'experiments/gui_factory/leases/crosscond-full-20261126'; res = {j['name']: j for j in json.loads((L / 'multi_child/result.json').read_text())['jobs']}
for name, job in plan['jobs'].items():
    j = res.get(name)
    if not j or j['state'] != 'exited' or j['exit_code'] != 0 or j['timed_out'] or j['violation']: out['problems'].append(f'job {name}: {j}')
    cond = job['checkpoint'].rsplit('_seed', 1)[0]; cp = RR / 'lora/runs' / job['checkpoint'] / 'checkpoint-02000'
    for c in job['cells']:
        tag = c['inference'] + ('_swap' if c.get('image_swap') else ''); ev = c['eval']; d = HERE / 'predictions' / job['checkpoint'] / tag; pf, mf = d / f'{ev}.jsonl', d / f'{ev}.meta.json'; key = f"{job['checkpoint']}/{tag}/{ev}"
        if not pf.exists() or not mf.exists(): out['problems'].append('missing ' + key); continue
        P = [json.loads(l) for l in pf.read_text().splitlines()]; m = json.loads(mf.read_text()); rows = DATA[ev]; chk = {}
        chk['rows'] = len(P) == N[ev] == m['n']; chk['order'] = [x['source_id'] for x in P] == [r['source_id'] for r in rows]; chk['hash'] = sha(pf) == m['predictions_sha256']
        chk['adapter'] = m['adapter_sha256'] == sha(cp / 'adapter_model.safetensors'); chk['prompt'] = all(x['user_text'] == IV.user_text(r, c['inference']) for x, r in zip(P, rows))
        chk['truth'] = all(x['truth_type'] == r['target']['action'] for x, r in zip(P, rows)); chk['no_partial'] = not (d / f'{ev}.jsonl.partial').exists(); chk['one_gpu'] = bool(m['visible_gpu']) and ',' not in m['visible_gpu']
        chk['code'] = m['interventions_sha256'] == sha(HERE / 'interventions.py') and m['cross_eval_sha256'] == sha(HERE / 'cross_eval.py'); chk['no_test'] = m['test_split_read'] is False
        chk['swap'] = (all(x.get('image_from_source_id') == don[x['source_id']]['source_id'] for x in P) if c.get('image_swap') else all('image_from_source_id' not in x for x in P))
        chk['scored'] = all(('step_correct' in x and 'raw_output' in x) for x in P)
        out['cells'][key] = {'n': len(P), 'sha256': m['predictions_sha256'], 'invalid': sum(not x['valid'] for x in P), 'empty_outputs': sum(not x['raw_output'].strip() for x in P), 'hit_token_limit': sum(x['new_tokens'] >= 96 for x in P),
                             'step_accuracy': round(100 * m['metrics']['step_accuracy'], 2), 'wall_seconds': m['wall_seconds'], 'generate_seconds_mean': m['generate_seconds_mean'], 'checks': chk}
        if not all(chk.values()): out['problems'].append(f'{key}: failed {[k for k, v in chk.items() if not v]}')
extra = [str(p.relative_to(HERE)) for p in (HERE / 'predictions').rglob('*') if p.is_file() and not (p.name.endswith('.jsonl') or p.name.endswith('.meta.json'))]
out['summary'] = {'jobs_in_plan': len(plan['jobs']), 'cells_expected': sum(len(j['cells']) for j in plan['jobs'].values()), 'cells_verified': sum(all(c['checks'].values()) for c in out['cells'].values()), 'generations': sum(c['n'] for c in out['cells'].values()),
                  'invalid_outputs_total': sum(c['invalid'] for c in out['cells'].values()), 'unexpected_files': extra, 'problems': len(out['problems']), 'total_generate_seconds': round(sum(c['n'] * c['generate_seconds_mean'] for c in out['cells'].values())),
                  'total_wall_seconds_in_cells': round(sum(c['wall_seconds'] for c in out['cells'].values()))}
(HERE / 'output_verification.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out['summary'], indent=1)); print(out['problems'][:10])
print('cells with invalid outputs:', {k: v['invalid'] for k, v in out['cells'].items() if v['invalid']})
