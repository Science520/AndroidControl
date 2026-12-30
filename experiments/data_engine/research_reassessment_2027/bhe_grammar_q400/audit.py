from core import *
import csv, subprocess, importlib.metadata as md, platform, collections, zipfile
from concurrent.futures import ThreadPoolExecutor
from render9 import KEYS,CELLS,T,DECODE
from PIL import Image
import numpy as np
from transformers import AutoTokenizer,GenerationConfig
from safetensors.numpy import load_file

def audit():
    assert RUN
    m=read(V/'manifest9.json')
    pins={}
    def check(p,h=None):
        a=digest(p)
        if h: assert a==h,p
        pins[str(p.relative_to(A))]=a
        return a
    for k,h in {'private/b.eval':'1770162339eab04ac60b923e177e30398efeb82ae463e4711dbec7be350bbefa',
        'private/Q2.cases':'1e0906427dd3331056669d45c8003febcfbd96b4133903c6807ddfadd78a516b',
        'private/Q2.gold':'2c6aac90d84d7fb0cf014d5c0e225337f75c448c7135d6fbfcf28566d4a836e9',
        'grammar9.py':'920d5460538d9d5e3458a692bfbf665308c510743c0b81f8fc3c48f66a29a1c9'}.items():assert m[k]==h
    for k,h in m.items():
        if '/' not in k or k in ('private/b.eval','private/Q2.cases','private/Q2.index','private/Q2.gold'):check(V/k,h)
    for f in ['BHE_Revision_Source.zip','BHE_Grammar_Codex_Prompt.md','reproduction/adapter-inventory.csv','reproduction/README.md','reproduction/predict.py','reproduction/restore.py','reproduction/replay.py','reproduction/qwen-environment.txt','reproduction/analysis-environment.txt']:check(A/f)
    assert zipfile.ZipFile(A/'BHE_Revision_Source.zip').testzip() is None
    for f in ['counts9_b.csv','manifest9.json','decision9.json']:check(V/f)
    log('pinned study hashes and source archive',len(pins))
    verified=read(BASE/'VERIFIED.json')
    assert verified['revision']==REV and verified['repo_id']=='Qwen/Qwen2.5-VL-3B-Instruct'
    for k,h in m.items():
        if REV in k:check((V/k).resolve(),h)
    for f in verified['files']:
        p=BASE/f['path']
        if str(p.relative_to(A)) in pins:assert pins[str(p.relative_to(A))]==f['sha256']
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    assert tok.pad_token_id==151643 and tok.eos_token_id==151645 and set(GenerationConfig.from_pretrained(BASE,local_files_only=True).eos_token_id)==ENDS
    assert T.RADIUS==.14 and DECODE==dict(do_sample=False,max_new_tokens=96,use_cache=True)
    log('verified base, tokenizer, EOS, radius',REV)
    inv=list(csv.DictReader((A/'reproduction/adapter-inventory.csv').open()))
    counts=list(csv.DictReader((V/'counts9_b.csv').open()))
    summary=[];dev=[]; totals=collections.defaultdict(collections.Counter)
    for s in SEEDS:
        parents=[]
        for arm in 'SZ':
            p=adapter(s,arm)
            job=p.parent.name
            d=p.parents[1]
            entry,=[r for r in inv if r['directory']==str(p.relative_to(A))]
            assert (int(entry['seed']),entry['arm'],entry['rank'],entry['base_path'])==(s,arm,'8',str(BASE.relative_to(A)))
            for path in [d/'launch.json',d/'audit.json',p/'manifest.json',p.parent/'fit.json',p.parent/'outputs']:check(path)
            assert read(d/'audit.json')['success']
            launch=read(d/'launch.json')
            t=launch['tasks'][job]
            assert (t['seed'],t['c'],t['n'],t['r'],t['blocks'],t['worker'])==(s,arm,6000,4432,[[0,4432,8]],'worker9.py')
            assert Path(t['inference'])==Q/'b.eval'
            parent=A/t['fork']
            assert parent.name=='1500'
            for f in (parent.parent/'fit.json',parent.parents[1]/'launch.json'):check(f)
            assert read(parent.parents[1]/'launch.json')['tasks'][parent.parent.name]['seed']==s
            fit=read(p.parent/'fit.json')
            assert fit['init']==read(parent.parent/'fit.json')['last'] and fit['steps']==1500
            parents.append((parent,fit['init']))
            manifest=read(p/'manifest.json')
            model=p/'adapter_model.safetensors'
            weight=check(model,manifest[model.name])
            config=check(p/'adapter_config.json',manifest['adapter_config.json'])
            assert weight==entry['weight_sha256'] and model.stat().st_size==int(entry['weight_bytes'])
            z=read(p/'adapter_config.json')
            assert z['r']==8 and z['lora_alpha']==16 and set(z['target_modules'])=={'q_proj','v_proj'} and Path(z['base_model_name_or_path']).name==REV
            h=hashlib.sha256()
            for name,v in sorted(load_file(model).items()):h.update(name.encode());h.update(v.astype('float32').tobytes())
            assert h.hexdigest()==fit['last']
            summary.append(dict(seed=s,arm=arm,step=3000,rank=8,path=entry['directory'],parent=t['fork'],init=fit['init'],final=fit['last'],weight=weight,config=config))
            rows=[r for r in counts if int(r['seed'])==s and r['arm']==arm]
            devstats={k:sum(int(r[k]) for r in rows if r['cell'] in ['d1','d2']) for k in ['n','Y','I','hit','click']}
            assert devstats['n']==32
            dev.append(dict(seed=s,arm=arm,**devstats,flag=devstats['I']>1 or devstats['Y']<18 or devstats['hit']<.3*devstats['click']))
            for fam,cs in FAM.items():
                for r in rows:
                    if r['cell'] in cs:totals[fam+arm].update({k:int(r[k]) for k in ['n','Y','I','M','extra']})
        assert parents[0]==parents[1]
    assert len({r['weight'] for r in summary})==16
    assert [list(totals[k].values()) for k in ['TS','TZ','XS','XZ']]==[[9600,5273,666,663,0],[9600,5670,15,14,0],[6400,2937,1482,0,1482],[6400,3842,6,0,6]]
    log('inventory, parents and archived totals verified',len(summary))
    data=read(Q/'b.eval');cases=read(Q/'Q2.cases');index=read(Q/'Q2.index')
    episodes=(V/'Q2_episodes.sha256').read_text().splitlines()
    assert len(cases)==len(index)==len(set(episodes))==len({x['sha'] for x in cases})==400
    assert len(data)==4432 and sum(x['folder']=='dev' for x in data)==32
    def image(i):
        c=cases[i];z=index[i]
        assert c['history'] and z['sha']==c['sha'] and z['source']==sha(c['source_id'])
        path=A/c['path'];check(path,c['sha'])
        with Image.open(path) as im:assert list(im.size)==z['size']
        p=Q/'Q2'/f'{i}.npy';check(p,z['pixels'])
        x=np.load(p,allow_pickle=False)
        assert x.shape==(np.prod(z['grid']),1176) and x.dtype==np.float32 and np.isfinite(x).all()
    with ThreadPoolExecutor(8) as pool:
        for i,_ in enumerate(pool.map(image,range(400)),1):
            if i%100==0:log('screens and pixels',i)
    selected=subset('production')
    assert len(selected)==2000 and {(x['i'],x['cell']) for j,x in selected}=={(i,c) for i in range(400) for c in CEL}
    sigs=[]
    for j,x in selected:
        z=index[x['i']]
        assert all(z[k]==x[k] for k in ['grid','pixels','sha'])
        ids=x['ids'];txt=tok.decode(ids,clean_up_tokenization_spaces=False)
        assert tok.encode(txt,add_special_tokens=False)==ids and sha(txt)==x['text'] and len(ids)+96<=2048
        assert txt.count('<|image_pad|>')==np.prod(x['grid'])//4
        key=KEYS[CELLS[x['cell']][2]]
        assert f'In your answer, replace KEY with "{key}".' in txt
        assert data[j]==x
        sigs.append([j,sha(dump(x))])
    assert len({v for j,v in sigs})==2000
    put(D/'signatures.json',sigs)
    for mod in list(sys.modules.values()):
        p=getattr(mod,'__file__',None)
        if p and Path(p).is_relative_to(B.parent) and not Path(p).is_relative_to(B):check(Path(p))
    for p in [B.parent/'lora/train_masked.py',B.parent/'reassessment_20261215/input_hashes.json']:check(p)
    put(D/'source_hashes.json',pins)
    put(O/'adapters.json',summary)
    put(O/'audit.json',dict(archive=totals,development=dev,retained=16,episodes=400,verified_screens=400,selected=2000,dev_excluded=32,
        input_signatures=digest(D/'signatures.json'),private_hash_index=digest(D/'source_hashes.json'),files=len(pins),
        public_pins={k:h for k,h in pins.items() if '/private/' not in k and '/screens' not in k and not k.endswith(('.jpg','.jpeg','.png','.webp'))},
        anchors={k:m[k] for k in ['private/b.eval','private/Q2.gold','private/Q2.cases','private/Q2.index','grammar9.py']}))
    versions={d.metadata['Name']:d.version for d in md.distributions() if d.metadata['Name']}
    for l in (A/'reproduction/qwen-environment.txt').read_text().splitlines():
        if '==' in l:
            pkg,v=l.split('==');assert md.version(pkg)==v,pkg
    put(O/'environment.json',dict(python=sys.version,platform=platform.platform(),packages=versions,base=REV,head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=A,text=True).strip(),initial_dirty_paths_private_sha256=digest(P/'initial.status'),initial_dirty_entries=len((P/'initial.status').read_text().splitlines())))
    log('all inputs, archived signatures and environment checked',len(sigs))
if __name__=='__main__':audit()
