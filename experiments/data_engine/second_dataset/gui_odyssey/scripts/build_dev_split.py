"""Episode-safe development split INSIDE the eligible pool (the official splits are not modified; all four official test sets stay sealed).
  dev        200 episodes, stratified by device x category, fixed by hash order
  train_pool every other eligible episode, minus any episode whose goal text equals a dev episode's goal text
  dev_steps  5 hash-selected steps per dev episode (all steps if fewer): the scored evaluation set
  train_subset 4,000 steps sampled from train_pool with seed 20261127 (same size as the AndroidControl subset)"""
import collections, hashlib, json, pathlib, random
D = pathlib.Path(__file__).resolve().parents[1]; R = [json.loads(l) for l in open(D / 'common/records_eligible.jsonl')]; norm = lambda s: ' '.join(s.casefold().split()); h = lambda s: hashlib.sha256(s.encode()).hexdigest()
eps = collections.defaultdict(list)
for r in R: eps[r['episode_id']].append(r)
strata = collections.defaultdict(list)
for e, v in eps.items(): strata[(v[0]['device_name'], v[0]['category'])].append(e)
N_DEV = 200; total = len(eps); dev = []
quota = {k: N_DEV * len(v) / total for k, v in strata.items()}; base = {k: int(q) for k, q in quota.items()}; rest = N_DEV - sum(base.values())
for k in sorted(quota, key=lambda k: (-(quota[k] - base[k]), k))[:rest]: base[k] += 1
for k in sorted(strata): dev += sorted(strata[k], key=lambda e: h('dev-v1:' + e))[:base[k]]
dev = sorted(dev); devset = set(dev); dev_goals = {norm(eps[e][0]['goal']) for e in dev}
dropped = sorted(e for e in eps if e not in devset and norm(eps[e][0]['goal']) in dev_goals); pool = sorted(e for e in eps if e not in devset and e not in set(dropped))
dev_steps = []
for e in dev:
    v = sorted(eps[e], key=lambda r: h('devstep-v1:' + r['source_id']))[:5]; dev_steps += sorted(r['source_id'] for r in v)
rng = random.Random(20261127); cand = sorted(r['source_id'] for e in pool for r in eps[e]); train_subset = sorted(rng.sample(cand, 4000))
by = {r['source_id']: r for r in R}; cnt = lambda ids: dict(collections.Counter(by[i]['target']['action'] for i in ids).most_common())
out = {'version': 'dev-v1', 'official_splits_modified': False, 'dev_episodes': dev, 'train_pool_episodes': pool, 'dropped_for_shared_goal_text': dropped, 'dev_steps': dev_steps, 'train_subset_steps': train_subset}
(D / 'splits/dev_split_v1.json').write_text(json.dumps(out)); S = {'dev_episodes': len(dev), 'dev_steps_scored': len(dev_steps), 'dev_all_steps': sum(len(eps[e]) for e in dev), 'train_pool_episodes': len(pool), 'train_pool_steps': len(cand), 'dropped_for_shared_goal_text': len(dropped),
     'train_subset_steps': len(train_subset), 'train_subset_episodes': len({by[i]['episode_id'] for i in train_subset}), 'episode_overlap_train_dev': len({by[i]['episode_id'] for i in train_subset} & devset),
     'goal_text_overlap_train_dev': len({norm(by[i]['goal']) for i in train_subset} & dev_goals), 'screenshot_name_overlap': len({by[i]['screenshot_file'] for i in train_subset} & {by[i]['screenshot_file'] for i in dev_steps}),
     'meta_tasks_in_dev': len({eps[e][0]['meta_task'] for e in dev}), 'dev_meta_tasks_also_in_train_pool': len({eps[e][0]['meta_task'] for e in dev} & {eps[e][0]['meta_task'] for e in pool}),
     'dev_apps': len({a for e in dev for a in eps[e][0]['apps']}), 'dev_apps_unseen_in_train_pool': len({a for e in dev for a in eps[e][0]['apps']} - {a for e in pool for a in eps[e][0]['apps']}),
     'dev_devices': dict(collections.Counter(eps[e][0]['device_name'] for e in dev)), 'dev_categories': dict(collections.Counter(eps[e][0]['category'] for e in dev)), 'dev_step_actions': cnt(dev_steps), 'train_subset_actions': cnt(train_subset),
     'dev_steps_with_history': sum(bool(by[i]['history']) for i in dev_steps), 'dev_first_steps': sum(by[i]['step_id'] == 0 for i in dev_steps), 'sealed_ids_in_any_set': len((devset | set(pool)) & set(json.loads((D / 'sealed_episode_ids.json').read_text()))),
     'split_file_sha256': hashlib.sha256((D / 'splits/dev_split_v1.json').read_bytes()).hexdigest()}
(D / 'audit/split_integrity.json').write_text(json.dumps(S, indent=1)); print(json.dumps(S))
