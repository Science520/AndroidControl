"""Local-only review packs. Reviewers receive only the index under private/, without codes."""
from protocol import *
from collections import Counter

def pack(val,raw,arms,label):
    candidates={}
    for arm in arms:
        for seed,lines in zip(SEEDS,raw[arm],strict=True):
            for r,s in zip(val,lines,strict=True):
                if not r['step_id']:
                    continue
                ok,typ,_=classify(s,r['target'])
                if typ=='invalid':
                    continue
                cell='match' if ok else ('launch_error' if typ=='open_app' else 'other_error')
                k=sha('blind-v1|'+key(seed,arm,r['source_id']))
                candidates[k]=cell,r,parse(s),arm,seed
    used=set()
    picked=[]
    # Stratification improves range of examples, never estimate prevalence from this pack.
    for c,n in [('launch_error',4),('other_error',5),('match',3)]:
        for k in sorted(candidates):
            typ,r,act,arm,seed=candidates[k]
            if typ!=c or r['episode_id'] in used: continue
            used.add(r['episode_id'])
            picked.append((sha('shuffle|'+k)[:10],dict(image=str(ROOT/r['screenshot']),goal=r['goal'],proposal=act),
                          dict(group=c,arm=arm,seed=seed,sid=r['source_id'])))
            n-=1
            if not n: break
    dest=HERE/'private'
    dest.mkdir(mode=0o700,exist_ok=True)
    save(dest/f'{label}_blind.json',{k:v for k,v,w in picked})
    save(dest/f'{label}_mapping.json',{k:w for k,v,w in picked})
    print('Local blind items',len(picked))

if __name__=='__main__':
    p=HERE/'private'
    if not (HERE/'audit_inputs.json').exists():
        raise SystemExit('Run audit first')
    inv=get(HERE/'audit_inputs.json')
    def read(f):
        record(f,inv[str(f.relative_to(ROOT))])
        return list(rows(f))
    v=read(A/'data/eval_validation.jsonl')
    src={}
    for a,cell in [('N','I1_Bm'),('D','I1')]:
        src[a]=[]
        for seed in SEEDS:
            by={x['source_id']:x for x in read(C/'predictions'/f'goal_history_seed{seed}'/cell/'validation.jsonl')}
            src[a].append([by[x['source_id']]['raw_output'] for x in v])
    pack(v,src,['D','N'],'archive')

