"""Gates for a wrong-context run (CPU). usage: check_wi_run.py RUN_ID   Rebuilds every prompt and compares; checks donors, leaks, hashes."""
import hashlib, json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; X = HERE.parent; RR = X.parent; sys.path.insert(0, str(HERE)); import wrong_interventions as W
RUN = HERE / 'runs' / sys.argv[1]; plan = json.loads((RUN / 'plan.json').read_text()); sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest(); h = lambda s: hashlib.sha256(s.encode()).hexdigest()
val = [json.loads(l) for l in (RR / 'lora/data/eval_validation.jsonl').read_text().splitlines()]; BY = {r['source_id']: r for r in val}; norm = lambda s: ' '.join(s.casefold().split()); dumps = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
ids = [r['source_id'] for r in val]
if plan.get('limit_ids'): ids = json.loads((X / plan['limit_ids']).read_text())[:plan.get('first') or None]
out = {'run': RUN.name, 'cells': {}, 'problems': [], 'frozen_files_match': all(sha(HERE / f) == v for f, v in plan['frozen_sha256'].items())}
for name, job in plan['jobs'].items():
    c = job['checkpoint'].rsplit('_seed', 1)[0]; cp = RR / 'lora/runs' / job['checkpoint'] / 'checkpoint-02000'
    for cell in job['cells']:
        layout, field, scheme, _ = W.CELLS[cell]; d = RUN / 'predictions' / job['checkpoint'] / cell; key = f"{job['checkpoint']}/{cell}"; pairing = json.loads((HERE / f'pairing_{field}_{scheme}.json').read_text())
        if not (d / 'validation.meta.json').exists(): out['problems'].append('missing ' + key); continue
        P = [json.loads(l) for l in (d / 'validation.jsonl').read_text().splitlines()]; m = json.loads((d / 'validation.meta.json').read_text()); chk = {}
        chk['rows_and_order'] = [p['source_id'] for p in P] == ids; chk['file_hash'] = sha(d / 'validation.jsonl') == m['predictions_sha256']; chk['adapter_hash'] = m['adapter_sha256'] == sha(cp / 'adapter_model.safetensors')
        chk['pairing_hash'] = m['pairing_sha256'] == sha(HERE / f'pairing_{field}_{scheme}.json') == plan['frozen_sha256'][f'pairing_{field}_{scheme}.json']; chk['donor_matches_pairing'] = all(p['donor_source_id'] == pairing[p['source_id']] for p in P)
        chk['donor_other_episode'] = all(BY[p['donor_source_id']]['episode_id'] != BY[p['source_id']]['episode_id'] for p in P); chk['donor_text_differs'] = all(norm(BY[p['donor_source_id']][field]) != norm(BY[p['source_id']][field]) for p in P)
        chk['prompt_equals_spec'] = all(p['user_text'] == W.user_text(cell, {k: BY[p['source_id']][k] for k in W.INPUT_FIELDS}, {k: BY[p['donor_source_id']][k] for k in W.INPUT_FIELDS}) and p['user_text_sha256'] == h(p['user_text']) for p in P)
        chk['donor_text_saved_exactly'] = all(p['donor_text'] == BY[p['donor_source_id']][field] for p in P)
        leak = 0
        for p in P:
            r, dn, t = BY[p['source_id']], BY[p['donor_source_id']], p['user_text']
            leak += ((('Instruction: ' + r['step_instruction'] + '\n') in t) if field == 'step_instruction' else (('Goal: ' + r['goal'] + '\n') in t))
            leak += (dumps(r['target']) in t and not (layout == 'I2' and r['target'] in r['history'])) + (dumps(dn['target']) in t and not (layout == 'I2' and dn['target'] in r['history']))
            leak += layout == 'I3' and ('Previous actions' in t or 'Goal:' in t)
        chk['no_forbidden_text'] = leak == 0; chk['no_target_fields_in_record'] = all(not ({'truth_type', 'target', 'step_correct', 'type_correct', 'recipient_target', 'donor_target'} & set(p)) for p in P)
        chk['code_hashes'] = m['frozen_sha256'] == plan['frozen_sha256']; chk['one_gpu'] = bool(m['visible_gpu']) and ',' not in m['visible_gpu']; chk['no_partial'] = not (d / 'validation.jsonl.partial').exists()
        out['cells'][key] = {'n': len(P), 'valid': m['valid_outputs'], 'generate_seconds_mean': m['generate_seconds_mean'], 'wall_seconds': m['wall_seconds'], 'peak_gpu_gib': round(m['peak_gpu_memory_bytes'] / 2**30, 2), 'checks': chk,
                             'examples': [{'recipient_true_text_NOT_in_prompt': BY[p['source_id']][field][:70], 'prompt': p['user_text'][:230], 'raw_output': p['raw_output'][:90]} for p in P[:2]]}
        if not all(chk.values()): out['problems'].append(f'{key}: failed {[k for k, v in chk.items() if not v]}')
tot = sum(c['n'] for c in out['cells'].values()); out['summary'] = {'cells_expected': sum(len(j['cells']) for j in plan['jobs'].values()), 'cells_passing': sum(all(c['checks'].values()) for c in out['cells'].values()), 'generations': tot,
                                                                 'invalid_outputs': tot - sum(c['valid'] for c in out['cells'].values()), 'problems': len(out['problems']), 'frozen_files_match': out['frozen_files_match'],
                                                                 'generate_seconds_per_example': round(sum(c['n'] * c['generate_seconds_mean'] for c in out['cells'].values()) / max(tot, 1), 3)}
(RUN / 'run_check.json').write_text(json.dumps(out, indent=1, ensure_ascii=False)); print(json.dumps(out['summary'])); print(out['problems'][:8])
if len(sys.argv) > 2:
    for k, c in out['cells'].items(): print('\n##', k, c['n'], c['valid']); [print('   ', json.dumps(e, ensure_ascii=False)) for e in c['examples']]
