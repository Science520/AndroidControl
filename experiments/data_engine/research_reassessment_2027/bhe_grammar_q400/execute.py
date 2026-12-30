from core import *
import subprocess, collections
from devices import verify
BS=8
def freeze():
    assert 'PASS negative masks' in (D/'tests.log').read_text()
    assert 'all inputs' in (D/'audit.log').read_text()
    code={f:digest(B/f) for f in 'protocol.md core.py env.sh audit.py devices.py tests.py infer.py execute.py'.split()}
    if not (O/'freeze.json').exists():
        put(O/'protocol.sha256',code['protocol.md']+'  protocol.md\n')
        put(O/'freeze.json',dict(dated=stamp(),run=RUN,code=code,batch=BS,inputs={k:digest(O/k) for k in ['adapters.json','environment.json','audit.json']},assignment=digest(D/'assignment.json'),tests=digest(D/'tests.log'),replay=digest(P/'replay.log')))
    frozen=read(O/'freeze.json')
    assert code==frozen['code'] and frozen['assignment']==digest(D/'assignment.json')
    for f,h in frozen['inputs'].items():assert digest(O/f)==h
    return digest(O/'freeze.json')
def validate(stage,config):
    expected=subset(stage);out={};metrics=collections.defaultdict(list)
    count=0;cards=read(D/'assignment.json')
    sigs={j:sha(dump(x)) for j,x in expected}
    for s in stage_seeds(stage):
        for cond in orders(s):
            folder=D/stage/str(s)/cond
            files=sorted(folder.glob('*.json'))
            assert len(files)*BS==len(expected)
            for n,p in enumerate(files):
                b=read(p);rows=b['rows']
                assert b['config']==config and b['run']==RUN and b['stage']==stage and b['device']==cards[s%2]['uuid']
                assert b['seed']==s and b['arm']+b['mode']==cond and b['batch']==n and len(rows)==BS
                batch=expected[n*BS:n*BS+BS]
                assert b['width']==max(len(x['ids']) for j,x in batch)
                for r,(j,x) in zip(rows,batch,strict=True):
                    assert (r['index'],r['i'],r['cell'],r['sig'],r['screen'])==(j,x['i'],x['cell'],sigs[j],x['sha'])
                    assert bool(r['callbacks'])==(cond[1]=='G') and r['hash']==sha(dump([r['ids'],r['text']]))
                    assert 0<len(r['ids'])<=96 and not ENDS.intersection(r['ids'][:-1])
                    assert r['eos']==(r['ids'][-1] in ENDS) and r['cap']==(not r['eos']) and (r['eos'] or len(r['ids'])==96)
                    count+=1
                out[str(p.relative_to(D))]=digest(p)
                if b['warm']:metrics[b['mode']].append(b)
        log('verified technical coverage',stage,s,count)
    assert count==dict(smoke=256,pilot=1600,production=64000)[stage]
    assert len(list((D/stage).glob('*/*/*.json')))==len(out)
    put(D/(stage+'.seal'),out)
    rates={k:sum(len(b['rows']) for b in v)/sum(b['generate_s'] for b in v) for k,v in metrics.items()}
    receipts=[read(p) for p in D.glob('attempts/'+stage+'-*/receipt.json')]
    assert receipts and all(r['same_identity'] and r['contexts_restored'] for r in receipts)
    summary=dict(run=RUN,config=config,stage=stage,count=count,batches=len(out),seal=digest(D/(stage+'.seal')),rates=rates,projection_h=32000*sum(1/r for r in rates.values())/3600,peak_bytes=max(b['allocated'] for v in metrics.values() for b in v),receipts=receipts)
    put(O/(stage+'.json'),summary)
    log('sealed',stage,count,rates,summary['projection_h'])
def main():
    assert RUN
    lk=lock(P/'flow.lock')
    assert not (O/'production.json').exists()
    config=freeze()
    log('frozen protocol and engine',config)
    cards=read(D/'assignment.json')
    (D/'attempts').mkdir(exist_ok=True)
    for stage in ['smoke','pilot','production']:
        if (O/(stage+'.json')).exists():
            assert read(O/(stage+'.json'))['seal']==digest(D/(stage+'.seal'))
            continue
        if stage=='production' and not (O/'production_settings.json').exists():
            put(O/'production_settings.json',dict(time=stamp(),config=config,pilot=digest(O/'pilot.json'),batch=BS,order={s:orders(s) for s in SEEDS},devices={s:cards[s%2]['uuid'] for s in SEEDS}))
        jobs=[]
        for i,c in enumerate(cards):
            seeds=[s for s in stage_seeds(stage) if s%2==i]
            if not seeds:continue
            prev=sorted(D.glob('attempts/'+stage+'-'+str(i)+'-*'))
            if prev:
                assert all((p/'receipt.json').exists() and read(p/'receipt.json')['contexts_restored'] for p in prev)
                if any((p/'done.json').exists() and read(p/'receipt.json')['exit_code']==0 for p in prev):continue
                assert os.getenv('BHE_INFRA_REASON'),'Provide documented infrastructure diagnosis'
            verify(c)
            path=D/'attempts'/f'{stage}-{i}-{uuid.uuid4().hex[:10]}'
            path.mkdir()
            put(path/'task.json',dict(stage=stage,seeds=seeds,gpu=i,batch=BS,config=config,assignment=digest(D/'assignment.json'),run=RUN,previous=[p.name for p in prev],reason=os.getenv('BHE_INFRA_REASON')))
            jobs.append(path)
        put(D/'manifest.json',dict(stage=stage,config=config,attempts=[p.name for p in jobs],time=stamp()),True)
        log('launch',stage,[p.name for p in jobs])
        ps=[subprocess.Popen([sys.executable,'-Bu',B/'devices.py','run',p]) for p in jobs]
        rc=[p.wait() for p in ps]
        assert not any(rc),rc
        validate(stage,config)
    put(D/'manifest.json',dict(stage='sealed',config=config,time=stamp()),True)
if __name__=='__main__':main()
