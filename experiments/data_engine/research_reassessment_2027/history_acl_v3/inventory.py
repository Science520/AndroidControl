"""CPU audit, ID-only split gate first. Never use candidate correctness for sampling."""
from v3 import *
from replicate import Near,bits4
from PIL import Image
import numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path.append(str(RR.parent/'v2'))
from dhash_screens import dh
go=RR.parent/'second_dataset/gui_odyssey'
def access():
    ids=read(P/'ordered.json')
    e={a.split(':')[1] for a,b in ids[4260:]}
    assert len(e)==490 and not e.intersection(y['episode'] for y in get(OLD/'eligible.json'))
    earlier=set()
    for c in ('dev','A','B','C','V'):
        earlier.update(x['source_id'].split(':')[1] for x in get(RR/f'history_format_v2/private/{c}.cases'))
    earlier.update(a.split(':')[1] for a,b in get(HERE/'private/cohort.json')['confirm'])
    assert len(earlier)==4260 and not e&earlier
    inv=[];expected={x['source_id']:x['screenshot_sha256'] for x in rows(A/'data/train_subset.jsonl')}
    for d in sorted((A/'runs').iterdir()):
        if not (d/'result.json').exists():continue
        z=get(d/'result.json')
        if z.get('mode')!='run' or not z.get('completed'):continue
        cfg=get(d/'config.json')
        ex=list(rows(d/'exposures.jsonl'))
        assert all(expected[r['source_id']]==r['screenshot_sha256'] and r['source_id'].split(':')[1] not in e for r in ex)
        assert len(ex)==8000 and cfg['steps']==z['optimizer_steps']==2000
        val=z['metrics']['validation']
        matches=cfg['condition']=='goal' and val['strict_validity']>=.95 and val['step_accuracy']>=.4
        inv.append(dict(name=d.name,valid=val['strict_validity'],n=val['n'],agreement=val['step_accuracy'],selected=matches,exposures=len(ex)))
    assert [v['name'] for v in inv if v['selected']]==['goal_seed20261125','goal_seed20261126']
    no_outputs=[J/'B3',J/'B9']+[RR/'history_format_v2/private'/f'{z}-{k}' for z in ('V','B3','B9','C9') for k in (1,2)]
    assert not any(p.exists() for p in no_outputs)
    assert read(RR/'history_format_v2/private/status.json')['state']=='DONE'
    leases=ROOT/'experiments/gui_factory/leases'
    recent=[p for p in leases.iterdir() if p.is_dir() and p.stat().st_mtime>=(leases/'transfer-A-20261216T072148Z-93079').stat().st_mtime and not p.name.startswith('acl3-')]
    print('inventory since A',sorted(z.name for z in recent))
    assert all(z.name.startswith(('transfer-A-','transfer-dev-','fmt2-C3-','fmt2-dev')) for z in recent)
    put(F/'exposure.json',dict(policies=inv,earlier=len(earlier),latest_leases=len(recent),overlap=0,training_rows=len(expected),gates_closed=True),True)
    log('exposure passed')
def pic(x):
    path=x['screenshot'];f=ROOT/path;h=digest(f)
    with Image.open(f) as im:
        rgb=im.convert('RGB'); pix=hashlib.sha256(str(rgb.size).encode()+rgb.tobytes()).hexdigest()
    _,bits=dh((h,path));return h,pix,bits4(bits)
def audit():
    eligible=set(get(go/'eligible_episode_ids.json'));sealed=set(get(go/'sealed_episode_ids.json'))
    parts=[get(go/f'raw/splits/{n}_split.json') for n in ('random','task','device','app')]
    split=lambda d,k:{s.removesuffix('.json') for s in d[k]}
    assert eligible==set.intersection(*(split(d,'train') for d in parts)) and sealed==set.union(*(split(d,'test') for d in parts)) and not eligible&sealed
    m=get(go/'raw/annotations_manifest.json')['files']
    fn=next(n for n in ast.parse((go/'scripts/adapter.py').read_text()).body if getattr(n,'name','')=='target')
    ns={};exec(compile(ast.Module(body=[fn],type_ignores=[]),'map','exec'),ns)
    by=collections.defaultdict(list)
    for x in rows(go/'common/records_eligible.jsonl'):
        assert x['episode_id'] in eligible
        by[x['episode_id']].append(x)
    assert set(by)==eligible
    for e,r in by.items():
        b=(go/f'raw/annotations/{e}.json').read_bytes()
        assert hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()==m[e]['git_blob_sha1']
        ep=json.loads(b)
        assert ep['episode_id']==e and ep['step_length']==len(r)
        for i,(v,w) in enumerate(zip(r,ep['steps'],strict=True)):
            assert v['step_id']==w['step']==i and v['target']==ns['target'](w) and v['goal']==ep['task_info']['instruction']
            assert v['history']==[y['target'] for y in r[max(0,i-3):i]] and Path(v['screenshot']).name==w['screenshot']
    st=collections.Counter();outside=set()
    for name in ['train_subset','eval_validation','eval_probe_labelled']:
        sub={v['episode_id'] for v in rows(go/f'train/data/{name}.jsonl')}
        assert sub<=eligible and not sub&outside
        outside|=sub;st[name]=len(sub)
    outside|={v['episode_id'] for v in rows(RR/'stage4/data/originals.jsonl') if v['dataset_id']=='gui_odyssey'}
    st['excluded_episodes']=len(outside);cand=[]
    for e in sorted(eligible-outside,key=lambda e:sha('acl3-go-order|'+e)):
        r=by[e]
        if len(r)<2:st['short']+=1;continue
        x=min(r[1:],key=lambda x:sha('acl3-go-cut|'+x['source_id']))
        t=x['target']['action']
        if t in ('recent_apps','complete','incomplete'):st[t]+=1;continue
        if any(not T.valid(z) for z in x['history']):st['history_unsupported']+=1;continue
        if not T.valid(x['target']) or not x['goal']:st['invalid']+=1;continue
        cand.append(x)
    st['comparable']=len(cand)
    cache={x['path']:x for x in rows(RR/'stage4/audit/image_cache.jsonl')}
    near=Near();pix=set()
    for k,u in cache.items():
        near.add(bits4(u['dhash']));pix.add(u['pixel_sha256'])
    for d in (go/'train/data',A/'data'):
        for r in rows(d/'train_subset.jsonl'):
            assert digest(ROOT/r['screenshot'])==cache[r['screenshot']]['sha256']==r['screenshot_sha256']
    earlier=set(sum(read(P/'ordered.json'),[]))
    hashes={r['screenshot']['sha256'] for r in rows(RR.parent/'v2/A/records.jsonl') if r['source_id'] in earlier}
    assert len(hashes)==9500
    with np.load(RR.parent/'v2/splits/dhash.npz',allow_pickle=False) as f:
        table={s:bits4(b) for s,b in zip(f['sha'],f['bits']) if s in hashes}
    assert set(table)==hashes
    for b0 in table.values():near.add(b0)
    log('candidate images',len(cand),st)
    records=[];truth={};selected=[]
    with ThreadPoolExecutor(6) as tp:
        for x,(h,p,b) in zip(cand,tp.map(pic,cand),strict=True):
            if p in pix:st['exact']+=1;continue
            if near.hit(b):st['near']+=1;continue
            if len(records)>=300:st['after_cap']+=1;continue
            pix.add(p);near.add(b);selected.append(b)
            records.append(dict(source_id=x['source_id'],goal=x['goal'],history=x['history'],path=x['screenshot'],sha=h))
            truth[x['source_id']]=x['target']
    assert len(records)==len(truth)==len(set(selected)) and all((b^g).bit_count()>2 for i,b in enumerate(selected) for g in selected[:i])
    assert all((b^g).bit_count()>2 for b in selected for g in table.values())
    ref=[bits4(z['dhash']) for z in cache.values()]
    assert all((b^g).bit_count()>2 for b in selected for g in ref)
    put(P/'O.cases',records,True);put(P/'O.gold',truth,True)
    put(F/'odyssey.json',dict(eligible=len(eligible),sealed=len(sealed),stages=st,selected=len(records),cache=len(cache),ac_images=len(table),surviving_near=0,surviving_exact=0,initial=get(HERE/'replication_inventory.json')['guiodyssey']),True)
    put(P/'inventory_inputs.json',INPUTS,True)
    log('odyssey audited',len(records),st)
if __name__=='__main__':access();audit()
