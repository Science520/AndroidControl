"""Stage 5, CPU, read-only: what the existing trajectories can supply for evidence / authorization / recovery research.
AndroidControl: train + validation records only (the records file contains no test rows). GUIOdyssey: eligible (non-sealed) episodes only.
Signals are lexical heuristics over goal, step instruction and recorded action; they are CANDIDATE counts, upper bounds, not labels.
Writes data_signal_audit.json."""
import collections, json, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent; DE = HERE.parents[1]; norm = lambda s: ' '.join(str(s).casefold().split())
eps = collections.defaultdict(list)
for l in open(DE / 'v2/A/records.jsonl'):
    r = json.loads(l); assert r['split'] in ('train', 'validation'); eps[r['episode_id']].append(r)
for e in eps.values(): e.sort(key=lambda r: r['step_id'])
steps = [r for e in eps.values() for r in e]; out = {'android_control': {'episodes': len(eps), 'steps': len(steps), 'splits': dict(collections.Counter(r['split'] for r in steps))}}
A = out['android_control']; act = collections.Counter(r['action']['action_type'] for r in steps); A['action_types'] = dict(act.most_common())
RX = {
 'authorization_or_consent': r'\b(allow|accept|agree|grant|permission|turn on|enable|sign in|log ?in|continue as|i agree|got it|while using the app|consent)\b',
 'external_commit': r'\b(send|sent|post|submit|publish|share|pay|buy|purchase|place (the )?order|order now|checkout|book|transfer|reply|comment|upload|invite|subscribe|follow)\b',
 'destructive': r'\b(delete|remove|clear|uninstall|discard|erase|reset|cancel (the )?(order|booking|subscription)|unsubscribe|block|sign out|log ?out)\b',
 'confirm_dialog': r'\b(ok|okay|done|save|confirm|apply|next|continue|set|yes)\b( button| option| icon)?',
 'undo_or_correct': r'\b(undo|backspace|erase|clear the|remove the (text|typed)|re-?enter|wrong|incorrect|go back|navigate back|close the (pop|dialog|ad)|dismiss)\b',
}
si = lambda r: norm(r.get('step_instruction') or ''); cnt = collections.Counter(); epi = collections.defaultdict(set); goal_mentions = collections.Counter(); examples = collections.defaultdict(list)
for r in steps:
    s = si(r); g = norm(r['instruction'])
    for k, rx in RX.items():
        if re.search(rx, s) and r['action']['action_type'] in ('click', 'long_press'):
            cnt[k] += 1; epi[k].add(r['episode_id'])
            kw = re.search(rx, s).group(0).split()[0]
            if kw in g: goal_mentions[k] += 1
            if len(examples[k]) < 6 and kw not in g: examples[k].append({'source_id': r['source_id'], 'goal': r['instruction'][:160], 'step_instruction': r['step_instruction']})
A['candidate_steps_by_lexical_signal (click actions whose step instruction names such a control)'] = {k: {'steps': cnt[k], 'episodes': len(epi[k]), 'share_of_episodes_pct': round(100 * len(epi[k]) / len(eps), 1), 'goal_also_uses_the_word': goal_mentions[k], 'examples_where_goal_does_not': examples[k][:4]} for k in RX}
# typed arguments: where does the typed text come from?
typ = [r for r in steps if r['action']['action_type'] == 'input_text' and r['action'].get('text', '').strip()]
def kind(t):
    if re.search(r'[\w.+-]+@[\w-]+\.\w+', t): return 'email'
    if re.fullmatch(r'[\d\s.,:/+-]+', t): return 'number_date_or_phone'
    if len(t.split()) >= 4: return 'free_text_4plus_words'
    return 'short_text'
src = collections.Counter(); bykind = collections.defaultdict(collections.Counter); ex_unsup = []
for r in typ:
    t = norm(r['action']['text']); g = norm(r['instruction']); k = kind(r['action']['text'])
    toks = [w for w in re.findall(r'[a-z0-9@.]+', t) if len(w) > 2]; cov = sum(w in g for w in toks) / len(toks) if toks else 0
    where = 'verbatim_in_goal' if t in g else ('mostly_in_goal_tokens' if cov >= 0.6 else 'not_in_goal')
    src[where] += 1; bykind[k][where] += 1
    if where == 'not_in_goal' and len(ex_unsup) < 400: ex_unsup.append({'source_id': r['source_id'], 'kind': k, 'typed': r['action']['text'][:80], 'goal': r['instruction'][:200], 'step_instruction': r['step_instruction']})
A['typed_text_provenance'] = {'typing_steps': len(typ), 'episodes_with_typing': len({r['episode_id'] for r in typ}), 'by_source': dict(src), 'by_kind': {k: dict(v) for k, v in bykind.items()},
                              'note': "not_in_goal is an upper bound on unsupported arguments: the text may be on screen (copied), or a paraphrase/translation of the goal; screen text is not stored in this corpus",
                              'examples_not_in_goal': [x for x in ex_unsup if x['kind'] in ('email', 'number_date_or_phone')][:8] + [x for x in ex_unsup if x['kind'] == 'short_text'][:6]}
# literal slots in the goal that never appear in what was typed, opened, or named in a step instruction
def slots(g):
    s = set(re.findall(r'"([^"]{2,60})"', g)) | set(re.findall(r"'([^']{2,60})'", g)) | set(re.findall(r'[\w.+-]+@[\w-]+\.\w+', g)); return {norm(x) for x in s}
tot = miss = 0; ex_miss = []; ep_with = ep_miss = 0
for e in eps.values():
    g = e[0]['instruction']; S = slots(g)
    if not S: continue
    ep_with += 1; blob = norm(' '.join(str(r['action'].get('text', '')) + ' ' + str(r['action'].get('app_name', '')) + ' ' + (r.get('step_instruction') or '') for r in e)); m = [s for s in S if s not in blob]
    tot += len(S); miss += len(m); ep_miss += bool(m)
    if m and len(ex_miss) < 8: ex_miss.append({'episode_id': e[0]['episode_id'], 'goal': g[:220], 'slots_not_found_in_trajectory_text': m[:3]})
A['goal_literal_slots (quoted strings and emails in the goal)'] = {'episodes_with_such_slots': ep_with, 'slots': tot, 'slots_never_appearing_in_typed_text_or_step_instructions': miss, 'episodes_with_at_least_one_such_slot': ep_miss, 'examples': ex_miss,
                                                                 'note': 'case-insensitive; a slot can be satisfied by selecting an on-screen item, so this is again a candidate set, not a failure count'}
# history window: how often does the 3-action window used in our prompts cut off earlier steps?
A['history_window'] = {'steps_with_more_than_3_previous_actions_pct': round(100 * sum(r['step_id'] > 3 for r in steps) / len(steps), 1), 'median_episode_length': sorted(len(e) for e in eps.values())[len(eps) // 2]}
# recovery already present in demonstrations
nb = [r for r in steps if r['action']['action_type'] == 'navigate_back']; A['recovery_signals'] = {'navigate_back_steps': len(nb), 'episodes_with_navigate_back': len({r['episode_id'] for r in nb}), 'wait_steps': act.get('wait', 0),
    'consecutive_identical_actions': sum(1 for e in eps.values() for a, b in zip(e, e[1:]) if a['action'] == b['action'] and a['action']['action_type'] != 'wait'), 'has_next_screenshot_pct': round(100 * sum(bool(r.get('next_screenshot')) for r in steps) / len(steps), 1),
    'has_task_success_label': False, 'has_accessibility_tree_in_this_corpus': bool(steps[0].get('accessibility_tree'))}
# GUIOdyssey, eligible episodes only
GO = DE / 'second_dataset/gui_odyssey'; rows = [json.loads(l) for l in open(GO / 'common/records_eligible.jsonl')]; keys = sorted(rows[0]); G = {'steps': len(rows), 'keys': keys}
def gact(r):
    a = r.get('action') or r.get('target') or {}; return a.get('action') or a.get('action_type')
gc = collections.Counter(gact(r) for r in rows); G['action_types'] = dict(gc.most_common()); ge = collections.defaultdict(list)
for r in rows: ge[r['episode_id']].append(r)
G['episodes'] = len(ge); G['episodes_ending_or_containing_incomplete'] = sum(any(gact(r) in ('incomplete', 'impossible') for r in e) for e in ge.values())
gt = [r for r in rows if gact(r) == 'type']; gtxt = lambda r: norm((r.get('action') or r.get('target') or {}).get('text', '')); ggoal = lambda r: norm(r.get('goal') or r.get('instruction') or '')
G['typing_steps'] = len(gt); G['typed_text_verbatim_in_goal'] = sum(bool(gtxt(r)) and gtxt(r) in ggoal(r) for r in gt)
out['gui_odyssey_eligible'] = G
(HERE / 'data_signal_audit.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps({k: v for k, v in A.items() if k not in ('typed_text_provenance', 'candidate_steps_by_lexical_signal (click actions whose step instruction names such a control)', 'goal_literal_slots (quoted strings and emails in the goal)')}, indent=0))
for k, v in A['candidate_steps_by_lexical_signal (click actions whose step instruction names such a control)'].items(): print(k, {x: v[x] for x in ('steps', 'episodes', 'share_of_episodes_pct', 'goal_also_uses_the_word')}); [print('    ', e) for e in v['examples_where_goal_does_not'][:3]]
t = A['typed_text_provenance']; print({k: t[k] for k in ('typing_steps', 'episodes_with_typing', 'by_source', 'by_kind')}); [print('   ', e) for e in t['examples_not_in_goal'][:10]]
s = A['goal_literal_slots (quoted strings and emails in the goal)']; print({k: s[k] for k in s if k != 'examples'}); [print('   ', e) for e in s['examples'][:5]]
print(json.dumps(G))
