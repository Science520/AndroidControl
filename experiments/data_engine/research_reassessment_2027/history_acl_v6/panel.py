"""Select a second cut only from previously unscored training-intersection episodes."""
from common4 import *
from inventory import go,Near,bits4,np,pic,ThreadPoolExecutor
def main():
    eligible=set(read(go/'eligible_episode_ids.json'))
    parts=[read(go/f'raw/splits/{n}_split.json') for n in ('random','task','device','app')]
    assert eligible==set.intersection(*[{e.removesuffix('.json') for e in p['train']} for p in parts])
    assert not eligible.intersection(read(go/'sealed_episode_ids.json')) and len(eligible)==4102
    by=collections.defaultdict(list); sid={}
    for r in rows(go/'common/records_eligible.jsonl'):
        assert r['episode_id'] in eligible
        by[r['episode_id']].append(r);sid[r['source_id']]=r
    used={v['episode_id'] for name in ('train_subset','eval_validation','eval_probe_labelled') for v in rows(go/f'train/data/{name}.jsonl')}
    used.update(v['episode_id'] for v in rows(RR/'stage4/data/originals.jsonl') if v['dataset_id']=='gui_odyssey')
    assert len(used)==2861
    old=[sid[x['source_id']] for path in [V/'private/O.cases',B4/'N.cases'] for x in read(path)]
    used.update(x['episode_id'] for x in old)
    assert len(used)==2861+862
    cache=list(rows(RR/'stage4/audit/image_cache.jsonl'))
    near=Near(); pix=set()
    for u in cache:near.add(bits4(u['dhash']));pix.add(u['pixel_sha256'])
    earlier=set(sum(read(V/'private/ordered.json'),[]))
    hashes={r['screenshot']['sha256'] for r in rows(RR.parent/'v2/A/records.jsonl') if r['source_id'] in earlier}
    with np.load(RR.parent/'v2/splits/dhash.npz',allow_pickle=False) as f:
        table={s:bits4(b) for s,b in zip(f['sha'],f['bits']) if s in hashes}
    assert len(table)==9500
    for b in table.values():near.add(b)
    cand=[];stats=collections.Counter()
    for e in sorted(eligible-used,key=lambda x:sha('v6-order|'+x)):
        r=by[e][1:]
        if not r:continue
        oldcut=min(r,key=lambda x:sha('acl3-go-cut|'+x['source_id']))
        valid=[x for x in r if x!=oldcut and x['goal'] and x['history'] and T.valid(x['target']) and all(T.valid(a) for a in x['history'])]
        if valid:cand.append(min(valid,key=lambda x:sha('v6-cut|'+x['source_id'])))
    log('available',len(eligible-used),len(cand))
    out=[];gold={};groups=[]
    with ThreadPoolExecutor(6) as tp:
        for h,p,b in tp.map(pic,old):
            pix.add(p);near.add(b)
        for x,(h,p,b) in zip(cand,tp.map(pic,cand),strict=True):
            if p in pix:stats['exact']+=1;continue
            if near.hit(b):stats['near']+=1;continue
            pix.add(p);near.add(b)
            out.append(dict(source_id=x['source_id'],goal=x['goal'],history=x['history'],path=x['screenshot'],sha=h))
            gold[x['source_id']]=x['target']
            groups.append([sorted(x['apps']),x['meta_task']])
    assert out and len(out)==len(gold)==len(set(sid[k]['episode_id'] for k in gold))
    put(Q/'R.cases',out,True);put(Q/'R.gold',gold,True);put(Q/'R.groups',groups,True)
    put(W/'panel.json',dict(eligible=len(eligible),excluded=len(used),candidate=len(cand),screen_filters=stats,selected=len(out),old_episode_overlap=0,goal_overlap=sum(x['goal'] in {u['goal'] for u in old} for x in out),lengths=collections.Counter(len(x['history']) for x in out),cases=digest(Q/'R.cases'),gold=digest(Q/'R.gold')),True)
    log('new panel',len(out))
if __name__=='__main__':main()
