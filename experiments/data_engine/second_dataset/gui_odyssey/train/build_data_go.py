"""Build the GUIOdyssey data files for the matched runs (CPU, after extraction). Eligible episodes only; no sealed episode is read."""
import collections, hashlib, json, pathlib, random
from PIL import Image
HERE = pathlib.Path(__file__).resolve().parent; D = HERE.parent; ROOT = HERE.parents[4]; sp = json.loads((D / 'splits/dev_split_v1.json').read_text()); h = lambda s: hashlib.sha256(s.encode()).hexdigest()
R = {}
for l in open(D / 'common/records_eligible.jsonl'):
    r = json.loads(l); R[r['source_id']] = r
sealed = set(json.loads((D / 'sealed_episode_ids.json').read_text())); pool = set(sp['train_pool_episodes']); tr_eps = {R[i]['episode_id'] for i in sp['train_subset_steps']}
by_ep = collections.defaultdict(list)
for r in R.values(): by_ep[r['episode_id']].append(r['source_id'])
held = [sorted(by_ep[e], key=lambda i: h('held-v1:' + i))[0] for e in sorted(pool - tr_eps, key=lambda e: h('heldep-v1:' + e))[:200]]


def row(i, split):
    r = R[i]; p = ROOT / r['screenshot']; b = p.read_bytes(); w, hh = Image.open(p).size; assert r['episode_id'] not in sealed and r['target']['action'] != 'scroll' or r['target'].get('direction')
    return {'source_id': i, 'episode_id': r['episode_id'], 'step_id': r['step_id'], 'split': split, 'screenshot': r['screenshot'], 'screenshot_sha256': hashlib.sha256(b).hexdigest(), 'width': w, 'height': hh, 'goal': r['goal'],
            'step_instruction': r['step_instruction'], 'history': r['history'], 'target': r['target'], 'device_name': r['device_name'], 'category': r['category'], 'apps': r['apps'], 'episode_length': r['episode_length']}


files = {'train_subset.jsonl': [row(i, 'train') for i in sp['train_subset_steps']], 'eval_validation.jsonl': [row(i, 'validation') for i in sp['dev_steps']], 'eval_probe_labelled.jsonl': [row(i, 'train') for i in held]}
(HERE / 'data').mkdir(exist_ok=True); man = {'dataset': 'gui_odyssey', 'split_version': sp['version'], 'split_file_sha256': hashlib.sha256((D / 'splits/dev_split_v1.json').read_bytes()).hexdigest(), 'test_split_read': False, 'files': {}}
for n, data in files.items():
    p = HERE / 'data' / n; p.write_text(''.join(json.dumps(d, ensure_ascii=False) + '\n' for d in data))
    man['files'][n] = {'rows': len(data), 'episodes': len({d['episode_id'] for d in data}), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'action_counts': dict(collections.Counter(d['target']['action'] for d in data)), 'rows_with_history': sum(bool(d['history']) for d in data),
                         'image_sizes': dict(collections.Counter(f"{d['width']}x{d['height']}" for d in data).most_common(8))}
te, ve, he = [{d['episode_id'] for d in files[n]} for n in files]; assert not (te & ve) and not (te & he) and not (ve & he); man['episode_overlap'] = 0
(HERE / 'data/manifest.json').write_text(json.dumps(man, indent=1)); print(json.dumps(man)[:1500])
