"""Freeze cases from unused train episodes. Screen decisions and cuts use no current targets."""
from collections import Counter,defaultdict
from itertools import combinations
import numpy as np
from protocol import *

def bits4(x):
    return int.from_bytes(b''.join(int(i).to_bytes(8,'big') for i in x),'big')

class Near:
    # Pigeonhole search. At most two differing bits implies one identical block.
    def __init__(self):
        self.buckets=defaultdict(set)
    def keys(self,b):
        return ((0,b>>170),(1,(b>>85)&((1<<85)-1)),(2,b&((1<<85)-1)))
    def add(self,b):
        for k in self.keys(b):
            self.buckets[k].add(b)
    def hit(self,b):
        return any((a^b).bit_count()<=2 for k in self.keys(b) for a in self.buckets.get(k,()))

def screen_audit():
    de=RR.parent
    p=de/'v2'
    # Use only input IDs from the review task definitions, never annotation exports.
    tr={r['episode_id'] for r in rows(A/'data/train_subset.jsonl')}
    for name in ['mix50','lowlevel']:
        assert tr=={r['episode_id'] for r in rows(RR/f'stage3/dose_response/data/train_{name}.jsonl')}
    excl={'adapter':tr,'discovery':{r['episode_id'] for r in rows(A/'data/eval_validation.jsonl')},
          'probe_train':{r['episode_id'] for r in rows(A/'data/eval_probe_labelled.jsonl')},
          'review_candidates':{t['data'][k].split(':')[1] for t in get(p/'R2/tasks_v2.json') for k in ('partner_source_id','source_id')},
          'pilot_inputs':{x['episode'] for x in get(RR/'stage5/annotation/pilot.json')},
          'stage4':{x['episode_id'] for x in rows(RR/'stage4/data/originals.jsonl') if x['dataset_id']=='android_control'}}
    # Stage A model-input files only. Link by screenshot hash, conservatively remove all episodes sharing any of those images.
    imgs={x['screenshot_sha256'] for name in ('stage_a','stage_a_v2') for x in rows(RR/f'stage5/{name}/cases.jsonl')}
    pool=defaultdict(list)
    p0=p/'A/records.jsonl'
    record(p0,get(A/'data/manifest.json')['source_records_sha256'])
    for r in rows(p0):
        assert r['split'] in ('train','validation')
        pool[r['episode_id']].append(r)
    assert len(pool)==13526
    excl['stageA_images']={e for e,seq in pool.items() if any(x['screenshot']['sha256'] in imgs for x in seq)}
    assert len(excl['stageA_images'])>=600
    blocked=set.union(*excl.values())
    assert all(e in blocked for e,v in pool.items() if v[0]['split']=='validation')
    # Existing pixels-only image fingerprint index. Subset by safe pool SHA, no held-out labels.
    p1=p/'splits/dhash.npz'
    record(p1)
    allowed={x[k]['sha256'] for v in pool.values() for x in v for k in ('screenshot','next_screenshot') if x[k]}
    with np.load(p1,allow_pickle=False) as f:
        table={s:bits4(b) for s,b in zip(f['sha'],f['bits']) if s in allowed}
    assert allowed==set(table)
    near=Near()
    for e in blocked.intersection(pool):
        for x in pool[e]:
            for k in ('screenshot','next_screenshot'):
                if x[k]:
                    near.add(table[x[k]['sha256']])
    # One task start and one uniformly ranked interruption per episode, selected before image filtering.
    stats=Counter()
    accepted=[]
    for e in sorted(set(pool)-blocked,key=lambda e:sha('resume-v1|'+str(e))):
        seq=sorted(pool[e],key=lambda r:r['step_id'])
        assert all(x['split']=='train' for x in seq)
        if len(seq)<2 or [x['step_id'] for x in seq]!=list(range(len(seq))):
            stats['short_or_gap']+=1
            continue
        j=min(range(1,len(seq)),key=lambda k:sha('cut-v1|'+seq[k]['source_id']))
        ps=[seq[0],seq[j]]
        h=[table[x['screenshot']['sha256']] for x in ps]
        if (h[0]^h[1]).bit_count()<=2 or any(near.hit(b) for b in h):
            stats['similar']+=1
            continue
        for b in h:
            near.add(b)
        accepted.append([x['source_id'] for x in ps])
    # Do not refill based on outcomes or launch support.
    plan=dict(dev=accepted[:60],confirm=accepted[60:1060])
    selected={x for pairs in plan.values() for pair in pairs for x in pair}
    assert len(selected)==2*(len(plan['dev'])+len(plan['confirm']))
    image_hashes={r['source_id']:r['screenshot']['sha256'] for seq in pool.values() for r in seq if r['source_id'] in selected}
    save(HERE/'private/cohort.json',dict(**plan,screens=image_hashes))
    return dict(excluded={k:len(s) for k,s in excl.items()},excluded_union=len(blocked&set(pool)),
                train_candidates=len(set(pool)-blocked),filters=dict(stats),passed=len(accepted),
                dev_pairs=len(plan['dev']),confirm_pairs=len(plan['confirm']),cohort_sha256=digest(HERE/'private/cohort.json'))

def odyssey():
    go=RR.parent/'second_dataset/gui_odyssey'
    eligible=set(get(go/'eligible_episode_ids.json'))
    actions=Counter()
    raw=Counter()
    previous=defaultdict(list)
    paths={}
    record(go/'scripts/adapter.py')
    for x in rows(go/'common/records_eligible.jsonl'):
        e=x['episode_id']
        assert e in eligible and len(previous[e])==x['step_id'] and x['history']==previous[e][-3:]
        actions[x['target']['action']]+=1
        raw[x['original']['action']]+=1
        previous[e].append(x['target'])
        paths[x['source_id']]=(x['screenshot'],e)
    assert set(previous)==eligible and len(paths)==62079
    cache={x['path']:x for x in rows(RR/'stage4/audit/image_cache.jsonl')}
    sub=list(rows(go/'train/data/train_subset.jsonl'))
    tr=[x['source_id'] for x in sub]
    dev={x['episode_id'] for x in rows(go/'train/data/eval_validation.jsonl')}
    va=[i for i,(path,e) in paths.items() if e in dev]
    assert not dev & {x['episode_id'] for x in sub}
    img=lambda i:cache[paths[i][0]]
    assert all(img(x['source_id'])['sha256']==x['screenshot_sha256'] for x in sub)
    b=defaultdict(list)
    for i in tr:
        b[bits4(img(i)['dhash'])].append(i)
    near=Near()
    for k in b: near.add(k)
    same=hits=0
    eps=set()
    for i in va:
        k=bits4(img(i)['dhash'])
        if near.hit(k):
            hits+=1
            for u in set().union(*(near.buckets.get(z,set()) for z in near.keys(k))):
                if (k^u).bit_count()<=2:
                    for j in b[u]:
                        eps.add(paths[j][1])
                        same+=int(img(i)['pixel_sha256']==img(j)['pixel_sha256'])
    return dict(eligible=len(eligible),actions=actions,raw_actions=raw,train=len(tr),dev=len(va),
                near_dev=hits,identical_rgb_pairs=same,affected_train_episodes=len(eps),
                train_byte_repeats=len(tr)-len({img(i)['sha256'] for i in tr}),
                dev_byte_repeats=len(va)-len({img(i)['sha256'] for i in va}))

if __name__=='__main__':
    (HERE/'private').mkdir(exist_ok=True,mode=0o700)
    s=screen_audit()
    print(s,flush=True)
    t=odyssey()
    print(t,flush=True)
    save(HERE/'replication_inventory.json',dict(androidcontrol=s,guiodyssey=t))
    save(HERE/'cohort_inputs.json',INPUTS)

