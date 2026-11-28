"""Training files for the stage-3 conditions (CPU). The SAME 4,000 steps in the SAME order as lora/data/train_subset.jsonl; only a flag
says whether an example shows its step instruction. Assignment is stratified by action type and nested (25% within 50% within 75%)."""
import collections, hashlib, json, pathlib, shutil
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parents[1]; src = RR / 'lora/data'; (HERE / 'data').mkdir(exist_ok=True); sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest(); h = lambda s: hashlib.sha256(s.encode()).hexdigest()
rows = [json.loads(l) for l in (src / 'train_subset.jsonl').read_text().splitlines()]; by_type = collections.defaultdict(list)
for r in rows: by_type[r['target']['action']].append(r['source_id'])
rank = {}
for t, ids in by_type.items():
    for k, i in enumerate(sorted(ids, key=lambda i: h('dose-v1:' + i))): rank[i] = (k + 0.5) / len(ids)      # position within its action type, in (0, 1)
man = {'derived_from': 'lora/data/train_subset.jsonl', 'source_train_sha256': sha(src / 'train_subset.jsonl'), 'assignment': 'dose-v1: sha256 rank within action type; instruction shown iff rank < fraction', 'test_split_read': False, 'files': {}}
def put(name, data):
    p = HERE / 'data' / name; p.write_text(''.join(json.dumps(d, ensure_ascii=False) + '\n' for d in data)); shown = [d for d in data if d.get('ctx_step', True)]
    man['files'][name] = {'rows': len(data), 'sha256': sha(p), 'same_ids_and_order_as_source': [d['source_id'] for d in data] == [r['source_id'] for r in rows], 'instruction_shown': len(shown),
                         'action_counts': dict(collections.Counter(d['target']['action'] for d in data)), 'action_counts_instruction_shown': dict(collections.Counter(d['target']['action'] for d in shown)),
                         'shown_share_by_action': {t: round(sum(d['target']['action'] == t for d in shown) / n, 3) for t, n in collections.Counter(d['target']['action'] for d in data).items()}}
for pc in (25, 50, 75): put(f'train_mix{pc}.jsonl', [{**r, 'ctx_step': rank[r['source_id']] < pc / 100} for r in rows])
put('train_lowlevel.jsonl', rows)
for n in ('eval_validation.jsonl', 'eval_probe_labelled.jsonl'):
    shutil.copyfile(src / n, HERE / 'data' / n); man['files'][n] = {'rows': sum(1 for _ in open(HERE / 'data' / n)), 'sha256': sha(HERE / 'data' / n), 'identical_to_lora_data': sha(HERE / 'data' / n) == sha(src / n)}
s = {pc: {json.loads(l)['source_id'] for l in open(HERE / 'data' / f'train_mix{pc}.jsonl') if json.loads(l)['ctx_step']} for pc in (25, 50, 75)}; man['nested'] = s[25] <= s[50] <= s[75]
(HERE / 'data/manifest.json').write_text(json.dumps(man, indent=1)); print(json.dumps({k: {a: v[a] for a in v if a in ('rows', 'instruction_shown', 'same_ids_and_order_as_source', 'shown_share_by_action', 'identical_to_lora_data')} for k, v in man['files'].items()}, indent=0)); print('nested', man['nested'])
