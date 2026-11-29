"""CPU check of every evaluation prompt the stage-3 plan will send to a model (no model, no GPU).
For each design cell: the builder only receives the allowed fields; a field that is not allowed must not appear in the prompt;
the target action must not appear; a wrong instruction must come from another episode and differ from the true one.
usage: check_ctx_prompts.py"""
import collections, json
import ctx_common as C
norm = lambda s: ' '.join(s.casefold().split()); dumps = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
rows = [json.loads(l) for l in (C.HERE / 'data/eval_validation.jsonl').read_text().splitlines()]; by = {r['source_id']: r for r in rows}
pairing = json.loads((C.RR / 'cross_condition/wrong_instruction/pairing_step_instruction_mismatched.json').read_text())
out = collections.OrderedDict(); total = 0
for mode, cells in C.DESIGN.items():
    for cell in cells + ['I3' if mode == 'mix' else 'I4']:
        allowed, dfield, build = C.CELLS[cell]; v = collections.Counter()
        for r in rows:
            d = by[pairing[r['source_id']]] if dfield else None
            if d and (d['episode_id'] == r['episode_id'] or norm(d[dfield]) == norm(r[dfield])): v['bad donor'] += 1
            text = build({k: r[k] for k in allowed}, d[dfield] if d else None); n = norm(text); given = norm(' '.join(str(r[k]) for k in allowed if k != 'history') + ' ' + (d[dfield] if d else '')); total += 1
            for k in ('goal', 'step_instruction'):
                if k not in allowed and len(norm(r[k])) >= 8 and norm(r[k]) in n and norm(r[k]) not in given: v[f'{k} present though not allowed'] += 1
            if 'history' not in allowed and r['history'] and dumps(r['history'][-1]) in text: v['history present though not allowed'] += 1
            if dumps(r['target']) in text and not ('history' in allowed and r['target'] in r['history']): v['target action present'] += 1
        out[f'{mode}/{cell}'] = dict(v)
print(json.dumps(out, indent=1)); print('prompts checked', total, 'violations', sum(sum(x.values()) for x in out.values()))
(C.HERE / 'check_ctx_prompts.json').write_text(json.dumps({'prompts_checked': total, 'violations_by_cell': out}, indent=1))
