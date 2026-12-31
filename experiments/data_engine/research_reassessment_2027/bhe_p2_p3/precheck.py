"""Verify inputs and common-parent continuations before model load."""
from study import *
from concurrent.futures import ThreadPoolExecutor
def main(old):
    files={}
    def pin(f,h=None):
        f=f.resolve() if not f.is_symlink() else f
        k=os.path.relpath(f,A)
        if h is None:h=digest(f)
        assert files.setdefault(k,h)==h
    for name,h in read(old/'source_hashes.json').items():pin(A/name,h)
    for name,h in read(V/'family9/inputs.json').items():
        if any(x in name for x in ['/net/glm/','/net/gemma/','/net/tars/','family9/']):pin(V/name,h)
    for f in ['Q2.cases','Q2.index','Q2.gold','b.eval','family/rep','family/train','family/dev','Q2.groups']:pin(Q/f)
    for f in ('inputs.json','scores.jsonl','production.seal','adapters.json','freeze.json'):pin(old/f)
    assert digest(old/'scores.jsonl')=='da526ee93c88e0d566ac5f5233117ad42d36a2092a6245ae822aed245384ab23'
    inventory={}
    for m,base in MODELS.items():
        assets=[p for p in base.iterdir() if p.suffix in ('.safetensors','.json','.jinja','.txt','.model')]
        assert any(p.suffix=='.safetensors' for p in assets)
        for f in assets:
            if os.path.relpath(f.resolve(),A) not in files:pin(f)
        log(m,len(assets))
    def add(m,s,a,p,fork,weights):
        assert s in seeds(m) and a in 'SZ'
        assert read(p/'adapter_config.json')['r']==8
        for name in ('adapter_config.json','adapter_model.safetensors'):pin(p/name,weights[name])
        key=m+str(s)+a
        assert key not in inventory
        inventory[key]=dict(folder=str(p.relative_to(A)),parent=fork,weight=weights['adapter_model.safetensors'],config=weights['adapter_config.json'])
    for z in read(old/'adapters.json'):
        s,a=z['seed'],z['arm'];p=adapter(s,a)
        t=read(p.parents[1]/'launch.json')['tasks'][p.parent.name]
        assert t['seed']==s and t['c']==a and t['n']==6000 and z['step']==3000
        add('q',s,a,p,t['fork'],read(p/'manifest.json'))
        assert z['weight']==inventory['q'+str(s)+a]['weight']
    for f in sorted(Q.glob('fr*-1/launch.json')):
        for job,t in read(f)['tasks'].items():
            if t['arm'] not in ['Z','S']:continue
            m,s,a=t['model'],t['seed'],t['arm']
            p=f.parent/job/'adapter'
            parent=Q/t['fork']
            b=read(parent.parents[1]/'launch.json')['tasks'][parent.parent.name]
            assert b['arm']=='parent' and b['seed']==s and b['model']==m and b['n']==t['n']==6000
            for d in [p,parent]:
                assert read(d.parent/'fit.json')['n']==6000
                assert sum(1 for _ in rows(d.parent/'exposures'))==6000
                pin(d.parent/'exposures');pin(d.parent/'fit.json');pin(d.parents[1]/'launch.json')
            add(m,s,a,p,t['fork'],read(p/'digest.json'))
    assert len({z['weight'] for z in inventory.values()})==52
    for m in MODELS:
        for s in seeds(m):
            assert len({inventory[m+str(s)+a]['parent'] for a in 'SZ'})==1
    log('paired',len(inventory),'pins',len(files))
    def check(k):
        assert digest(A/k)==files[k],k
    with ThreadPoolExecutor(8) as pool:list(pool.map(check,files))
    put(D/'models',inventory);put(D/'pins',files)
    log('verified')
if __name__=='__main__':main(Path(sys.argv[1]))
