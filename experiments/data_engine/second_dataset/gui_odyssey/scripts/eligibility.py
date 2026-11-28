"""Which episodes may be used. Reads ONLY the official split id lists. Sealed = test of ANY official split."""
import json, pathlib
D = pathlib.Path(__file__).resolve().parents[1]; sp = {n: json.loads((D / f'raw/splits/{n}_split.json').read_text()) for n in ('random', 'task', 'device', 'app')}
ids = lambda v: {x.replace('.json', '') for x in v}
sealed = sorted(set().union(*[ids(s['test']) for s in sp.values()])); eligible = sorted(set.intersection(*[ids(s['train']) for s in sp.values()])); assert not set(sealed) & set(eligible)
(D / 'eligible_episode_ids.json').write_text(json.dumps(eligible)); (D / 'sealed_episode_ids.json').write_text(json.dumps(sealed))
print(json.dumps({'eligible': len(eligible), 'sealed': len(sealed), 'official': {n: {'train': len(s['train']), 'test': len(s['test'])} for n, s in sp.items()}}))
