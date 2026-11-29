"""Integrity gates for the stage-3 training runs and their evaluation cells (CPU). usage: check_ctx_run.py EVAL_RUN_ID LEASE_DIR"""
import hashlib, json, pathlib, subprocess, sys
import ctx_common as C
HERE = C.HERE; RR = C.RR; ROOT = RR.parents[2]; RUN = sys.argv[1]; LEASE = pathlib.Path(sys.argv[2]); SEEDS = [20261125, 20261126, 20261127]; E = HERE / 'evals' / RUN; plan = json.loads((E / 'plan.json').read_text())
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
J = lambda p: json.loads(pathlib.Path(p).read_text()); out = {'eval_run': RUN, 'lease': str(LEASE), 'frozen_files_match_plan': all(sha(HERE / f) == v for f, v in plan['frozen_sha256'].items()), 'training_runs': {}, 'evaluation_cells': {}, 'problems': []}
man = J(HERE / 'data/manifest.json'); res_l = {j['name']: j for j in J(LEASE / 'result.json')['jobs']} if (LEASE / 'result.json').exists() else {}
SAME = ['steps', 'gradient_accumulation', 'batch_size', 'learning_rate', 'optimizer', 'weight_decay', 'warmup_steps', 'max_pixels', 'min_pixels', 'lora', 'model_revision', 'system_prompt_sha256', 'train_rows', 'image_exposure_budget', 'schedule_sha256', 'validation_loss_ids_sha256', 'checkpoint_rule', 'final_test_used']
for c in ('mix50', 'lowlevel'):
    for s in SEEDS:
        name = f'{c}_seed{s}'; run = HERE / 'runs' / name; o = {}
        try:
            res = J(run / 'result.json'); conf = J(run / 'config.json'); wrap = J(run / 'wrapper.json'); cp = run / 'checkpoint-02000'; cm = J(cp / 'manifest.json'); ref = J(RR / 'lora/runs' / f'step_seed{s}' / 'config.json'); tr = [json.loads(l) for l in (run / 'training.jsonl').read_text().splitlines()]
            pv = subprocess.run([sys.executable, str(HERE / 'verify_training_prompts.py'), str(run)], capture_output=True, text=True, cwd=str(HERE)); v = J(run / 'prompt_verification.json') if pv.returncode == 0 else {'ok': False, 'error': pv.stderr[-300:]}
            lj = res_l.get('train_' + name, {})
            o = {'completed': res['completed'], 'optimizer_steps': res['optimizer_steps'], 'image_exposures': res['image_exposures'], 'seed': conf['seed'], 'true_condition': wrap['true_condition'], 'test_evaluation': res['test_evaluation'], 'base_weights_modified': res['base_weights_modified'],
                 'config_equal_to_C_same_seed': {k: conf.get(k) == ref.get(k) for k in SAME}, 'config_differences_from_C': {k: [conf.get(k), ref.get(k)] for k in SAME if conf.get(k) != ref.get(k)}, 'train_masked_sha256': conf['source_code_sha256'], 'train_masked_sha256_of_C_run': ref['source_code_sha256'],
                 'wrapper_hashes_match_plan': wrap['train_ctx_sha256'] == plan['frozen_sha256']['train_ctx.py'] and wrap['ctx_common_sha256'] == plan['frozen_sha256']['ctx_common.py'] and wrap['train_masked_sha256'] == plan['frozen_sha256']['../../lora/train_masked.py'],
                 'training_file_sha256_matches_manifest': sha(HERE / 'data' / f'train_{c}.jsonl') == man['files'][f'train_{c}.jsonl']['sha256'], 'checkpoint_step': cm['step'], 'checkpoint_files_match_manifest': all(sha(cp / n) == h for n, h in cm['files'].items()),
                 'adapter_sha256': cm['files']['adapter_model.safetensors'], 'training_log_rows': len(tr), 'loss_first_50': round(res['training_loss_first_50_mean'], 4), 'loss_last_50': round(res['training_loss_last_50_mean'], 4), 'final_validation_loss': round(res['final_validation_loss'], 4),
                 'train_seconds': round(res['train_seconds']), 'total_seconds': round(res['total_seconds']), 'peak_gpu_memory_gib': round(res['peak_gpu_memory_bytes'] / 2 ** 30, 2), 'native_step_accuracy': res['metrics'].get('validation', {}).get('step_accuracy') if isinstance(res.get('metrics'), dict) else None,
                 'prompt_verification': {k: v.get(k) for k in ('ok', 'logged_prompts', 'logged_prompts_not_matching_a_rebuilt_prompt', 'training_exposures', 'exposures_matched_in_order_to_a_logged_training_prompt', 'exposure_order_equals_seeded_schedule', 'exposures_with_instruction_shown', 'exposures_without_instruction', 'error')},
                 'lease_job': {k: lj.get(k) for k in ('exit_code', 'gpu_index', 'gpu_uuid', 'identity', 'runtime_seconds', 'peak_gpu_memory_mib', 'mean_gpu_utilization', 'violation', 'timed_out')}, 'lease_recorded_in_config': conf.get('lease'), 'visible_gpu': conf.get('visible_gpu')}
            o['ok'] = bool(o['completed'] and o['optimizer_steps'] == 2000 and o['image_exposures'] == 8000 and o['seed'] == s and o['true_condition'] == c and not o['test_evaluation'] and not o['base_weights_modified'] and all(o['config_equal_to_C_same_seed'].values()) and o['wrapper_hashes_match_plan']
                           and o['training_file_sha256_matches_manifest'] and o['checkpoint_step'] == 2000 and o['checkpoint_files_match_manifest'] and o['training_log_rows'] == 2000 and v.get('ok') and lj.get('exit_code') == 0)
        except Exception as e:  # noqa: BLE001
            o = {'ok': False, 'error': repr(e)}
        out['training_runs'][name] = o
        if not o['ok']: out['problems'].append('training ' + name)
rows = [json.loads(l) for l in (HERE / 'data/eval_validation.jsonl').read_text().splitlines()]; ids = [r['source_id'] for r in rows]; by = {r['source_id']: r for r in rows}
pairing = J(RR / 'cross_condition/wrong_instruction/pairing_step_instruction_mismatched.json'); gens = 0
for jn, job in plan['jobs'].items():
    for cell in job['cells']:
        d = E / 'predictions' / job['checkpoint'] / cell; key = f"{job['checkpoint']}/{cell}"; o = {}
        try:
            meta = J(d / 'validation.meta.json'); P = [json.loads(l) for l in (d / 'validation.jsonl').read_text().splitlines()]; allowed, dfield, build = C.CELLS[cell]; okp = True
            for p in P:
                r = by[p['source_id']]; dn = by[pairing[r['source_id']]] if dfield else None
                okp &= p['user_text'] == build({k: r[k] for k in allowed}, dn[dfield] if dn else None) and (not dn or p.get('donor_source_id') == dn['source_id'])
            o = {'n': len(P), 'rows_and_order': [p['source_id'] for p in P] == ids, 'predictions_sha256_matches_meta': sha(d / 'validation.jsonl') == meta['predictions_sha256'], 'adapter_matches_checkpoint': meta['adapter_sha256'] == out['training_runs'][job['checkpoint']].get('adapter_sha256'),
                 'prompt_equals_specification': bool(okp), 'no_partial_file': not (d / 'validation.jsonl.partial').exists(), 'targets_held_by_model_process': meta['targets_held_by_this_process'], 'test_split_read': meta['test_split_read'], 'frozen_hashes_in_meta_match_plan': meta['frozen_sha256'] == plan['frozen_sha256'],
                 'invalid_outputs': sum(not p['valid'] for p in P), 'generate_seconds_mean': meta['generate_seconds_mean'], 'wall_seconds': meta['wall_seconds'], 'true_condition': meta['true_condition'], 'seed': meta['seed'], 'lease': meta.get('lease'), 'visible_gpu': meta.get('visible_gpu')}
            o['ok'] = bool(o['n'] == 690 and o['rows_and_order'] and o['predictions_sha256_matches_meta'] and o['adapter_matches_checkpoint'] and o['prompt_equals_specification'] and o['no_partial_file'] and not o['targets_held_by_model_process'] and not o['test_split_read'] and o['frozen_hashes_in_meta_match_plan']); gens += o['n']
        except Exception as e:  # noqa: BLE001
            o = {'ok': False, 'error': repr(e)}
        out['evaluation_cells'][key] = o
        if not o['ok']: out['problems'].append('cell ' + key)
audit = J(RR / 'cross_condition/audit_phase0.json')['checkpoints']; ck = {n: sha(RR / 'lora/runs' / n / 'checkpoint-02000/adapter_model.safetensors') in json.dumps(a) for n, a in audit.items() if (RR / 'lora/runs' / n / 'checkpoint-02000').exists()}
out['original_checkpoints_unchanged'] = {'checked': len(ck), 'all_match': all(ck.values())}
listing = subprocess.run("find experiments/data_engine/research_reassessment_2027/cross_condition/predictions experiments/data_engine/research_reassessment_2027/cross_condition/wrong_instruction/runs/wi_20261127a/predictions experiments/data_engine/research_reassessment_2027/stage3/format_shift/runs/fs_20261128a/predictions -type f | sort | xargs sha256sum | sha256sum | cut -c1-32", shell=True, capture_output=True, text=True, cwd=str(ROOT)).stdout.strip()
out['earlier_predictions_unchanged'] = listing == (HERE / 'earlier_predictions_before.sha').read_text().strip()
out['summary'] = {'training_runs_ok': sum(o['ok'] for o in out['training_runs'].values()), 'of': len(out['training_runs']), 'cells_ok': sum(o['ok'] for o in out['evaluation_cells'].values()), 'cells_expected': sum(len(j['cells']) for j in plan['jobs'].values()), 'generations': gens,
                  'invalid_outputs': sum(o.get('invalid_outputs', 0) for o in out['evaluation_cells'].values()), 'problems': len(out['problems'])}
(E / 'run_check.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out['summary'])); print(out['problems'][:20]); print('frozen', out['frozen_files_match_plan'], 'original checkpoints', out['original_checkpoints_unchanged'], 'earlier predictions unchanged', out['earlier_predictions_unchanged'])
