"""Wrong-instruction control: deterministic donor pairing and audit (CPU only; NOTHING is launched by this file).

For each validation step a donor step from a DIFFERENT episode supplies the text (step instruction, or goal). The screenshot,
prompt layout and history stay the recipient's own. The recipient's target stays the scoring reference; donor targets are used
for scoring only ("did the model do what the wrong text says?") and are never placed in a prompt.

Two pairings:
  random      first step in hash order from another episode whose text differs from the recipient's
  mismatched  same, and additionally the donor's target action differs in TYPE and the texts share no content word
Writes pairing_random.json, pairing_mismatched.json, pairing_audit.json."""
import collections, hashlib, json, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parents[1]
rows = [json.loads(l) for l in (RR / 'lora/data/eval_validation.jsonl').read_text().splitlines()]
norm = lambda s: ' '.join(s.casefold().split()); STOP = set('the a an to on in of and for at is it this that with by from into click tap press select open go then now your my app button icon option page screen'.split())
words = lambda s: {w for w in re.findall(r'[a-z0-9]+', s.casefold()) if w not in STOP and len(w) > 1}
h = lambda tag, r: hashlib.sha256(f'{tag}:{r["source_id"]}'.encode()).hexdigest()


def pair(field, scheme):
    order = sorted(rows, key=lambda r: h(f'wrong-{field}-{scheme}', r)); n = len(order); out = {}
    for i, r in enumerate(order):
        for k in range(1, n):
            d = order[(i + k) % n]
            if d['episode_id'] == r['episode_id'] or norm(d[field]) == norm(r[field]): continue
            if field == 'step_instruction' and norm(d['goal']) == norm(r['goal']): continue  # same task recorded twice
            if scheme == 'mismatched' and (d['target']['action'] == r['target']['action'] or words(d[field]) & words(r[field])): continue
            out[r['source_id']] = d['source_id']; break
        else: raise RuntimeError('no donor for ' + r['source_id'])
    return out


by = {r['source_id']: r for r in rows}; audit = {}
for field in ('step_instruction', 'goal'):
    for scheme in ('random', 'mismatched'):
        p = pair(field, scheme); assert pair(field, scheme) == p and len(p) == len(rows)
        (HERE / f'pairing_{field}_{scheme}.json').write_text(json.dumps(p, indent=0))
        R = [(by[a], by[b]) for a, b in p.items()]; jac = [len(words(r[field]) & words(d[field])) / max(1, len(words(r[field]) | words(d[field]))) for r, d in R]
        typed = lambda r: r['target'].get('text') or r['target'].get('app_name') or ''
        audit[f'{field}/{scheme}'] = {
            'steps': len(R), 'donor_same_episode': sum(r['episode_id'] == d['episode_id'] for r, d in R), 'donor_identical_text': sum(norm(r[field]) == norm(d[field]) for r, d in R),
            'donor_same_goal': sum(norm(r['goal']) == norm(d['goal']) for r, d in R), 'distinct_donors': len({d['source_id'] for _, d in R}), 'max_times_one_donor_used': max(collections.Counter(d['source_id'] for _, d in R).values()),
            'donor_target_same_action_type': sum(r['target']['action'] == d['target']['action'] for r, d in R),
            'donor_target_identical_to_recipient_target (following the wrong text would still be scored correct)': sum(r['target'] == d['target'] for r, d in R),
            'donor_target_would_score_correct_against_recipient (type match, and argument match for non-pointer actions)': sum(r['target']['action'] == d['target']['action'] and (r['target']['action'] in ('click', 'long_press') or r['target'] == d['target']) for r, d in R),
            'texts_sharing_a_content_word': sum(j > 0 for j in jac), 'mean_content_word_jaccard': round(sum(jac) / len(jac), 4),
            'recipient_answer_string_present_in_donor_text (type / open_app only)': sum(bool(typed(r)) and norm(typed(r)) in norm(d[field]) for r, d in R),
            'recipient_by_action': dict(collections.Counter(r['target']['action'] for r, _ in R)), 'donor_by_action': dict(collections.Counter(d['target']['action'] for _, d in R)),
            'donor_action_given_recipient_action': {a: dict(collections.Counter(d['target']['action'] for r, d in R if r['target']['action'] == a)) for a in ('click', 'scroll', 'wait', 'type', 'open_app', 'back')},
            'examples': [{'recipient_text': r[field][:90], 'recipient_target': r['target'], 'donor_text': d[field][:90], 'donor_target_for_scoring_only': d['target']} for r, d in R[:4]]}
(HERE / 'pairing_audit.json').write_text(json.dumps(audit, indent=1, ensure_ascii=False))
for k, v in audit.items(): print(k, {a: b for a, b in v.items() if a not in ('examples', 'donor_action_given_recipient_action', 'recipient_by_action')})
print(json.dumps(audit['step_instruction/random']['examples'], ensure_ascii=False)[:900])
