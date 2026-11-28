import collections, json, pathlib, re, statistics
D = pathlib.Path(__file__).resolve().parents[1]; R = [json.loads(l) for l in open(D / 'common/records_eligible.jsonl')]; idx = {e['episode_id']: e for e in json.loads((D / 'raw/all_annot.json').read_text())}
elig = set(json.loads((D / 'eligible_episode_ids.json').read_text())); sealed = set(json.loads((D / 'sealed_episode_ids.json').read_text())); norm = lambda s: ' '.join((s or '').casefold().split())
eps = collections.defaultdict(list)
for r in R: eps[r['episode_id']].append(r)
A = {'episodes': len(eps), 'steps': len(R)}
A['target_actions'] = dict(collections.Counter((r['target'] or {}).get('action') for r in R).most_common()); A['original_actions'] = dict(collections.Counter(r['original']['action'] for r in R).most_common())
A['scroll_directions'] = dict(collections.Counter(r['target'].get('direction') for r in R if r['target']['action'] == 'scroll'))
A['missing'] = {f: sum(r[f] is None for r in R) for f in ('goal', 'goal_task', 'step_instruction', 'apps', 'category', 'device_name', 'meta_task')}; A['missing']['context'] = sum(not (r['original']['context'] or '').strip() for r in R)
A['empty_typed_text'] = sum(r['target']['action'] == 'type' and not (r['target']['text'] or '').strip() for r in R)
L = [len(v) for v in eps.values()]; A['episode_length'] = {'min': min(L), 'q25': sorted(L)[len(L) // 4], 'median': statistics.median(L), 'q75': sorted(L)[3 * len(L) // 4], 'max': max(L), 'mean': round(statistics.mean(L), 2)}
A['history_length'] = dict(collections.Counter(len(r['history']) for r in R)); A['devices'] = dict(collections.Counter(v[0]['device_name'] for v in eps.values())); A['categories'] = dict(collections.Counter(v[0]['category'] for v in eps.values()))
apps = collections.Counter(a for v in eps.values() for a in v[0]['apps']); A['apps'] = {'distinct': len(apps), 'apps_per_episode': dict(collections.Counter(len(v[0]['apps']) for v in eps.values())), 'top10': apps.most_common(10), 'apps_with_<5_episodes': sum(c < 5 for c in apps.values())}
A['meta_tasks'] = len({v[0]['meta_task'] for v in eps.values()}); A['distinct_goals'] = len({norm(v[0]['goal']) for v in eps.values()}); A['episodes_sharing_a_goal_text'] = len(eps) - A['distinct_goals']
A['last_action'] = dict(collections.Counter(v[-1]['target']['action'] for v in eps.values())); A['first_action'] = dict(collections.Counter(v[0]['target']['action'] for v in eps.values()))
A['terminal_steps_not_last'] = sum(r['target']['action'] in ('complete', 'incomplete') and r['step_id'] != r['episode_length'] - 1 for r in R)
# how much of the answer is in the text
ty = [r for r in R if r['target']['action'] == 'type' and r['target']['text'].strip()]; A['typed_text_in'] = {'n': len(ty), 'step_instruction': sum(norm(r['target']['text']) in norm(r['step_instruction']) for r in ty), 'goal': sum(norm(r['target']['text']) in norm(r['goal']) for r in ty)}
sc = [r for r in R if r['target']['action'] == 'scroll']; A['scroll_instruction_names_a_direction'] = {'n': len(sc), 'mentions_up_down_left_right': sum(bool(re.search(r'\b(up|down|left|right|upward|downward)\b', norm(r['step_instruction']))) for r in sc)}
kw = {'home': r'\bhome\b', 'back': r'\b(back|previous)\b', 'recent_apps': r'\b(recent|switch|app switcher|overview)\b', 'complete': r'\b(complete|completed|finish|finished|done)\b', 'scroll': r'\b(scroll|swipe)\b', 'type': r'\b(type|enter|input|search for|write)\b', 'click': r'\b(tap|click|press|select|open|choose|go to)\b'}
A['step_instruction_names_the_action_type'] = {a: {'n': sum(r['target']['action'] == a for r in R), 'matches_keyword': sum(r['target']['action'] == a and bool(re.search(p, norm(r['step_instruction']))) for r in R)} for a, p in kw.items()}
A['step_instruction_words'] = {'median': statistics.median(len((r['step_instruction'] or '').split()) for r in R), 'goal_median': statistics.median(len(v[0]['goal'].split()) for v in eps.values())}
A['repeat_previous_action'] = sum(bool(r['history']) and r['history'][-1] == r['target'] for r in R); A['first_step_is_click_from_home_screen'] = A['first_action'].get('click', 0)
A['step_instruction_distinct'] = len({norm(r['step_instruction']) for r in R}); A['most_common_step_instructions'] = collections.Counter(norm(r['step_instruction']) for r in R).most_common(6)
# index-level view of sealed vs eligible (ids, device, category only; sealed annotations were never downloaded)
A['index'] = {'all_episodes': len(idx), 'eligible': len(elig), 'sealed': len(sealed), 'all_steps': sum(e['step_length'] for e in idx.values()), 'eligible_steps': sum(idx[e]['step_length'] for e in elig), 'sealed_steps': sum(idx[e]['step_length'] for e in sealed),
              'eligible_devices': dict(collections.Counter(idx[e]['device_name'] for e in elig)), 'sealed_devices': dict(collections.Counter(idx[e]['device_name'] for e in sealed)),
              'goal_text_shared_between_eligible_and_sealed': len({norm(idx[e]['instruction']) for e in elig} & {norm(idx[e]['instruction']) for e in sealed})}
(D / 'audit/schema_audit.json').write_text(json.dumps(A, indent=1, ensure_ascii=False)); print(json.dumps(A, ensure_ascii=False)[:5200])
