from pathlib import Path
import numpy as np,json,collections,hashlib
D=Path(__file__).resolve().parent
V=D.parents[1]/'v2'
def episodes(path):
    return {r['episode_id'] for r in map(json.loads,path.open()) if r['split']=='train'}
ep=episodes(V/'splits/train.jsonl')
with np.load(D.parent/'audit/ladder_train_oof.npz') as f:
    assert np.array_equal(f['keep'],np.arange(74279)) and len(f['first'])==74279
assert len(ep)==13389 and ep==episodes(V/'A/records.jsonl')
r=json.load((D/'private/R.cases').open())
s=sum(any(a['action'] in ('click','long_press') for a in x['history']) for x in r)
assert s==272
print('Eligible Q 0. R length counts',collections.Counter(len(x['history']) for x in r),'P eligible',s)
