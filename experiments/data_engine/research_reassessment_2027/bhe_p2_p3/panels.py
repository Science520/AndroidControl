"""CPU-only source audit, selecting eligible demonstrations without model outputs."""
from study import *
from select9 import norm,template,pic,Near,bits4,T,target
from collections import Counter,defaultdict
import ast,numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
root=V.parent
go=root.parent/'second_dataset/gui_odyssey'
salt='bhe-p23-v1|'
sources={}
def source(p):
    sources[os.path.relpath(p,A)]=digest(p)
    return p
def main():
    ids=set(read(source(go/'eligible_episode_ids.json')))
    assert len(ids)==4102
    panels={};prior=[];flow=Counter();seen=set()
    def register(key,es):
        es=set(es);assert es<=ids
        panels[key]=es
        flow[key]=len(es-seen);seen.update(es)
    for f in ['train_subset','eval_validation','eval_probe_labelled']:
        register(f,(x['episode_id'] for x in rows(source(go/f'train/data/{f}.jsonl'))))
    register('stage4',(x['episode_id'] for x in rows(source(root/'stage4/data/originals.jsonl')) if x['dataset_id']=='gui_odyssey'))
    for f in sorted(root.glob('history*/private/*.cases')):
        cases=read(source(f))
        prior.extend(cases)
        es={x['source_id'].split(':')[1] for x in cases if x['source_id'].startswith('go:')}
        if es:panels[f.stem]=es
    for k in ('R','N','O'):register(k,panels[k])
    log(flow,len(seen),{k:len(v) for k,v in panels.items()})
    assert len(seen)==2861+862+277 and not panels["R"]&(panels["O"]|panels["N"]) and len(panels['R'])==277 and len(panels['N'])==562
    log('prior exclusions',flow)
    data=defaultdict(list)
    for x in rows(source(go/'common/records_eligible.jsonl')):
        assert x['episode_id'] in ids and x['provenance']['official_split_membership'].startswith('train in')
        data[x['episode_id']].append(x)
    assert set(data)==ids
    by=defaultdict(list)
    for r in rows(source(root.parent/'v2/splits/train.jsonl')):by[str(r['episode_id'])].append(r)
    ac=read(Q/'Q2.cases');gold=read(Q/'Q2.gold');ix=read(Q/'Q2.index')
    ep=(V/'Q2_episodes.sha256').read_text().splitlines()
    for i,x in enumerate(ac):
        _,e,j=x['source_id'].split(':');j=int(j);seq=by[e];y=seq[j]
        assert ep[i]==sha('ac8-episode-v1|'+e) and ix[i]['source']==sha(x['source_id'])
        assert y['source_id']==x['source_id'] and y['instruction']==x['goal'] and y['screenshot']['sha256']==x['sha']
        assert target(y)==gold[x['source_id']] and x['history']==[target(r) for r in seq[max(0,j-3):j]]
        assert ix[i]['pixels']==digest(Q/'Q2'/f'{i}.npy')
    assert len(set(ep))==len(gold)==len(ac)==400
    near=Near();pix=set();exact=set()
    for u in rows(source(root/'stage4/audit/image_cache.jsonl')):
        near.add(bits4(u['dhash']));exact.add(u['sha256']);pix.add(u['pixel_sha256'])
    # Conservative superset of earlier AC screens, restricted to train.
    allow={x['screenshot']['sha256'] for seq in by.values() for x in seq}
    with np.load(root.parent/'v2/splits/dhash.npz',allow_pickle=False) as d:
        table={s:bits4(b) for s,b in zip(d['sha'],d['bits']) if s in allow}
    assert set(table)==allow
    for b in table.values():near.add(b)
    exact.update(allow)
    unknown={x['path']:x['sha'] for x in prior if 'sha'in x and x['sha'] not in exact}
    def verify(path):
        h,p,b=pic(dict(screenshot=path));assert h==unknown[path];return h,p,b
    def add(h,p,b):
        near.add(b);exact.add(h);pix.add(p)
    with ThreadPoolExecutor(10) as pool:
        for res in pool.map(verify,unknown):add(*res)
    log('earlier images',len(unknown),len(exact))
    fn=next(n for n in ast.parse(source(go/'scripts/adapter.py').read_text()).body if getattr(n,'name','')=='target')
    ns={};exec(compile(ast.Module(body=[fn],type_ignores=[]),'conversion','exec'),ns)
    m=read(source(go/'raw/annotations_manifest.json'))['files']
    def candidate(e):
        seq=data[e];raw=source(go/'raw/annotations'/f'{e}.json').read_bytes()
        assert hashlib.sha1(b'blob %d\0'%len(raw)+raw).hexdigest()==m[e]['git_blob_sha1']
        ep=json.loads(raw);assert ep['episode_id']==e and len(seq)==ep['step_length']
        for i,(x,s) in enumerate(zip(seq,ep['steps'],strict=True)):
            assert x['source_id']==f'go:{e}:{i}' and s['step']==i and x['step_id']==i
            assert x['target']==ns['target'](s) and x['goal']==ep['task_info']['instruction']
            assert x['history']==[r['target'] for r in seq[max(0,i-3):i]] and Path(x['screenshot']).name==s['screenshot']
        fail=Counter()
        for x in sorted(seq[1:],key=lambda v:sha(salt+v['source_id'])):
            events=x['history']+[x['target']]
            if not x['goal'] or not all(a and T.valid(a) for a in events):fail['unsupported']+=1;continue
            if not any(len(a)>1 for a in x['history']):fail['no_arguments']+=1;continue
            f=A/x['screenshot']
            if not f.is_file():fail['absent_image']+=1;continue
            with Image.open(f) as im:
                if im.size!=(int(x['device_w']),int(x['device_h'])) or im.getexif().get(274,1)!=1:fail['geometry']+=1;continue
            return x,pic(x),fail
        return None,None,fail
    out=[];truth={};step=Counter();audit={}
    with ThreadPoolExecutor(10) as pool:
        for e,(x,v,fail) in zip(order:=sorted(ids-seen,key=lambda e:sha(salt+e)),pool.map(candidate,order)):
            step.update(fail)
            if not x:reason='no_eligible'
            elif v[0] in exact or v[1] in pix:reason='exact'
            elif near.hit(v[2]):reason='near'
            elif len(out)>=400:reason='after_cap'
            else:
                add(*v);reason='selected'
                out.append(dict(source_id=x['source_id'],goal=x['goal'],path=x['screenshot'],sha=v[0],history=x['history']))
                truth[x['source_id']]=x['target']
            flow[reason]+=1;audit[e]=[reason,x and x['step_id'],fail]
    assert sum(flow.values())==len(ids) and len(out)>0
    log('B',flow,step)
    def tags(e):
        x=data[e][0];return norm(x['goal'] or ''),template(x['goal'] or ''),tuple(sorted(set(map(norm,x['apps'])))),norm(x['meta_task'] or '')
    overlaps={};panels['all_prior']=seen
    selected=[x['source_id'].split(':')[1] for x in out]
    dis=[True]*len(out)
    for k,es in panels.items():
        old=[tags(e) for e in es]
        tests=[]
        for i in range(4):
            exists={r[i] for r in old if r[i]}
            tests.append(sum(tags(e)[i] in exists for e in selected))
            if i in (1,3) and k=='all_prior':dis=[d and bool(tags(e)[i]) and tags(e)[i] not in exists for d,e in zip(dis,selected)]
        tests.append(sum(bool(set(tags(e)[2])&{a for r in old for a in r[2]}) for e in selected))
        overlaps[k]=[len(es)]+tests
    put(D/'sources',sources);put(D/'selection',audit);put(D/'cases',dict(A=ac,B=out))
    put(D/'references',dict(A=gold,B=truth))
    put(D/'group',dict(A=[template(x['goal']) for x in ac],B=[template(x['goal']) for x in out],disjoint=dis))
    put(D/'flow',dict(flow=flow,steps=step,overlap=overlaps,disjoint=sum(dis),ac_hashes=len(allow)))
if __name__=='__main__':main()
