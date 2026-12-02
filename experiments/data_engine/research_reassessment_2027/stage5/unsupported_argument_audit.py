"""Stage 5, CPU, existing predictions only (no inference): when a fine-tuned checkpoint emits a typing or app-opening action,
is the typed text / app name supported by the text it was given? 'Supported' = the normalised argument is a substring of the
prompt text (goal, history, step instruction as given in that cell). With no text in the prompt every such argument is unsupported
by text; it may still be read off the screenshot, which this audit cannot check. Validation split only. Writes unsupported_argument_audit.json."""
import collections, json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parent; X = RR / 'cross_condition'; S3 = RR / 'stage3'; SEEDS = [20261125, 20261126, 20261127]
norm = lambda s: ' '.join(str(s).casefold().split()); val = [json.loads(l) for l in (RR / 'lora/data/eval_validation.jsonl').read_text().splitlines()]; IDS = [r['source_id'] for r in val]
OLD = {'A': 'screen', 'B': 'goal_history', 'C': 'step'}; NEW = {'M': 'mix50', 'L': 'lowlevel'}; NATIVE = {'A': 'I0', 'B': 'I2', 'C': 'I3', 'M': 'I3', 'L': 'I4'}
GIVEN = {'I0': (), 'I1': ('goal',), 'I2': ('goal', 'history'), 'I3': ('step_instruction',), 'I4': ('goal', 'history', 'step_instruction')}
def path(m, s, cell):
    if m in OLD:
        c = OLD[m]; return RR / 'lora/runs' / f'{c}_seed{s}' / 'predictions_validation.jsonl' if cell == NATIVE[m] else X / 'predictions' / f'{c}_seed{s}' / cell / 'validation.jsonl'
    c = NEW[m]; return S3 / 'dose_response/runs' / f'{c}_seed{s}' / 'predictions_validation.jsonl' if cell == NATIVE[m] else S3 / 'dose_response/evals/ctx_20261128b/predictions' / f'{c}_seed{s}' / cell / 'validation.jsonl'
def parsed(row):
    if isinstance(row.get('parsed'), dict): return row['parsed']
    try: return json.loads(row['raw_output'])
    except Exception: return None
out = {}
for m in 'ABCML':
    for cell in ('I0', 'I1', 'I2', 'I3', 'I4'):
        ps = [path(m, s, cell) for s in SEEDS]
        if not all(p.exists() for p in ps): continue
        n = typ = typ_un = app = app_un = 0; on_truth_type = collections.Counter(); ex = []
        for p in ps:
            rows = [json.loads(l) for l in p.read_text().splitlines()]; assert [r['source_id'] for r in rows] == IDS
            for r, v in zip(rows, val):
                a = parsed(r); n += 1; ctx = norm(' '.join(json.dumps(v[k], ensure_ascii=False) if k == 'history' else str(v[k]) for k in GIVEN[cell]))
                if v['target']['action'] == 'type': on_truth_type['types something' if a and a.get('action') == 'type' else ('wait' if a and a.get('action') == 'wait' else 'other action')] += 1
                if not a: continue
                if a.get('action') == 'type' and str(a.get('text', '')).strip():
                    typ += 1; u = norm(a['text']) not in ctx; typ_un += u
                    if u and len(ex) < 4: ex.append({'source_id': v['source_id'], 'typed_by_model': a['text'][:60], 'true_action': v['target'], 'goal': v['goal'][:120]})
                if a.get('action') == 'open_app' and str(a.get('app_name', '')).strip():
                    app += 1; app_un += norm(a['app_name']) not in ctx
        out[f'{m}/{cell}'] = {'predictions': n, 'typing_predictions': typ, 'typed_text_not_in_prompt_text': typ_un, 'pct_unsupported_of_typing': round(100 * typ_un / typ, 1) if typ else None, 'unsupported_typing_per_100_steps': round(100 * typ_un / n, 2),
                              'open_app_predictions': app, 'app_name_not_in_prompt_text': app_un, 'on_true_typing_steps (159 = 53 x 3 seeds)': dict(on_truth_type), 'examples': ex}
(HERE / 'unsupported_argument_audit.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
for k, v in out.items(): print(k, {x: v[x] for x in ('typing_predictions', 'typed_text_not_in_prompt_text', 'pct_unsupported_of_typing', 'open_app_predictions', 'app_name_not_in_prompt_text')}, v['on_true_typing_steps (159 = 53 x 3 seeds)'], v['examples'][:2] if k.endswith('I0') or k.endswith('I1') else '')
