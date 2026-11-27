"""Smoke-test gates (CPU). Reads smoke/predictions and the stored native predictions; writes smoke_check.json."""
import collections, json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parent; sys.path.insert(0, str(HERE)); import interventions as IV
val = {r['source_id']: r for r in map(json.loads, (RR / 'lora/data/eval_validation.jsonl').read_text().splitlines())}
out = {'native_reproduction': {}, 'cells': {}, 'prompt_checks': {}}; tot = same = 0
for d in sorted((HERE / 'smoke/predictions').iterdir()):
    c = d.name.rsplit('_seed', 1)[0]; stored = {x['source_id']: x for x in map(json.loads, (RR / 'lora/runs' / d.name / 'predictions_validation.jsonl').read_text().splitlines())}
    for cell in sorted(d.iterdir()):
        if not (cell / 'validation.meta.json').exists(): out['cells'][f'{d.name}/{cell.name}'] = 'INCOMPLETE'; continue
        P = [json.loads(l) for l in (cell / 'validation.jsonl').read_text().splitlines()]; m = json.loads((cell / 'validation.meta.json').read_text()); iid = cell.name
        bad_prompt = sum(x['user_text'] != IV.user_text(val[x['source_id']], iid) for x in P); allowed = IV.INTERVENTIONS[iid][0]; leak = 0
        for x in P:
            r = val[x['source_id']]; t = x['user_text']
            leak += ('goal' not in allowed and r['goal'].strip() in t) or ('step_instruction' not in allowed and ('Instruction: ' + r['step_instruction']) in t) or ('history' not in allowed and '1. {' in t)
            leak += IV.dumps(r['target']) in t and not ('history' in allowed and r['target'] in r['history'])  # a repeated earlier action is legitimate history
        out['cells'][f'{d.name}/{iid}'] = {'n': len(P), 'native': m['native'], 'step_accuracy': round(100 * m['metrics']['step_accuracy'], 1), 'type_accuracy': round(100 * m['metrics']['action_type_accuracy'], 1), 'strict_validity': round(100 * m['metrics']['strict_validity'], 1),
                                           'prompt_mismatch_with_spec': bad_prompt, 'forbidden_field_or_target_in_prompt': int(leak), 'generate_seconds_mean': m['generate_seconds_mean'], 'wall_seconds': m['wall_seconds'], 'peak_gpu_gib': round(m['peak_gpu_memory_bytes'] / 2**30, 2),
                                           'predicted_types': dict(collections.Counter(x.get('pred_type', 'INVALID') for x in P)), 'example_invalid': [x['raw_output'][:80] for x in P if not x['valid']][:3]}
        if m['native']:
            diff = [x['source_id'] for x in P if x['raw_output'] != stored[x['source_id']]['raw_output']]; sc = sum(x['step_correct'] != stored[x['source_id']]['step_correct'] for x in P)
            ptok = sum(x['prompt_tokens'] != stored[x['source_id']]['prompt_tokens'] for x in P); tot += len(P); same += len(P) - len(diff)
            out['native_reproduction'][d.name] = {'n': len(P), 'raw_output_identical': len(P) - len(diff), 'step_correct_flips': sc, 'prompt_token_count_mismatch': ptok,
                                                  'examples': [(i, stored[i]['raw_output'], next(x['raw_output'] for x in P if x['source_id'] == i)) for i in diff[:4]]}
out['native_total'] = {'n': tot, 'identical': same, 'all_identical': tot == same and len(out['native_reproduction']) == 9}
(HERE / 'smoke_check.json').write_text(json.dumps(out, indent=1, ensure_ascii=False)); print(json.dumps(out['native_total'])); 
for k, v in out['native_reproduction'].items(): print(k, v['n'], v['raw_output_identical'], v['step_correct_flips'], v['prompt_token_count_mismatch'], v['examples'][:2])
for k, v in out['cells'].items(): print(k, v if isinstance(v, str) else {a: v[a] for a in ('n', 'native', 'step_accuracy', 'type_accuracy', 'strict_validity', 'prompt_mismatch_with_spec', 'forbidden_field_or_target_in_prompt', 'generate_seconds_mean', 'peak_gpu_gib', 'example_invalid')})
