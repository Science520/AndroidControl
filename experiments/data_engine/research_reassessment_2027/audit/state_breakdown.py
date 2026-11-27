"""CPU: what the pixel-near-identical cross-episode groups consist of (train only)."""
import collections, json, re, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parents[1] / "v2"))
from lib import V2, Data, actions_equivalent
D = Data(); tr = D.train
keys = json.load(open(V2 / "splits/train_screen_keys.json")); clus = np.load(V2 / "splits/train_dhash_cluster.npy"); c = dict(zip(keys, clus.tolist()))
g = collections.defaultdict(list)
for i in tr: g[c[D.rows[i]["screenshot"]["sha256"]]].append(int(i))
cross = [m for m in g.values() if len({D.ep[i] for i in m}) > 1]
sizes = sorted((len(m) for m in cross), reverse=True)
ty = collections.Counter(); grp = collections.Counter(); steps_in_tap_contrast = set()
for m in cross:
    kinds = set()
    for a in range(len(m)):
        for b in range(a + 1, len(m)):
            i, j = m[a], m[b]
            if D.ep[i] == D.ep[j] or D.text[i].lower() == D.text[j].lower() or actions_equivalent(D.acts[i], D.acts[j]): continue
            k = tuple(sorted((D.acts[i]["type"], D.acts[j]["type"]))); ty[k] += 1; kinds.add(k)
            if k == ("tap", "tap"): steps_in_tap_contrast.update((i, j))
    for k in kinds: grp[k] += 1
out = {"cross_episode_groups": len(cross), "largest_group_sizes": sizes[:10], "groups_size<=4": sum(s <= 4 for s in sizes),
       "contrast_pairs_by_action_types": {"|".join(k): v for k, v in ty.most_common(12)}, "groups_with_contrast_by_action_types": {"|".join(k): v for k, v in grp.most_common(12)},
       "steps_in_tap_vs_tap_contrast_pairs": len(steps_in_tap_contrast), "episodes_in_tap_vs_tap_contrast_pairs": len({D.ep[i] for i in steps_in_tap_contrast})}
(HERE / "state_breakdown.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
