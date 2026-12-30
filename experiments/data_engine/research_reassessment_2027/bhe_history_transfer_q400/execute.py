"""Technical smoke, production, sealing and utilization recording. No reference joins."""
from core import *
from devices import verify
import subprocess,collections,math
BS=8

def freeze():
    assert RUN and 'all inputs' in (D/'audit.log').read_text() and 'all prompts' in (D/'templates.log').read_text()
    assert digest(B/'devices.py')==digest(B.parent/'bhe_grammar_q400/devices.py')
    scripts='core.py devices.py env.sh audit.py eligibility.py templates.py precheck.sh infer.py execute.py score_run.py analyze.py run.sh protocol.md sources.md'
    code={k:digest(B/k) for k in scripts.split()}
    files='audit.json environment.json adapters.json coverage.json cases.json lengths.csv matching.json'
    inputs={k:digest(O/k) for k in files.split()}
    assert read(O/'matching.json')['inputs']==digest(D/'inputs.json')
    assert read(O/'coverage.json')['ax_digest']==digest(D/'ax.json')
    assert not read(O/'matching.json')['unmatched']
    candidates=read(O/'coverage.json')['eligible']
    assert candidates==sorted(i for i,x in subset('production','N'))==sorted(i for i,x in subset('production','R'))
    assert read(O/'coverage.json')['outcomes']==0 and 0<len(candidates)<=400
    for c in read(D/'assignment.json'):verify(c)
    if not (O/'freeze.json').exists():
        assert not (D/'attempts').exists()
        put(O/'freeze.json',dict(run=RUN,dated=stamp(),code=code,inputs=inputs,eligible=candidates,
            conditions=['R','N'],tests=['d_S','D'],batch=BS,seed_order={s:orders(s) for s in SEEDS},
            assignment=digest(D/'assignment.json'),smoke=[i for i,x in subset('smoke','R')]))
    f=read(O/'freeze.json')
    assert f['code']==code and f['inputs']==inputs and f['assignment']==digest(D/'assignment.json')
    return digest(O/'freeze.json')

def batches(stage,config):
    cards=read(D/'assignment.json')
    weights={(x['seed'],x['arm']):x['weight'] for x in read(O/'adapters.json')}
    assert digest(D/'inputs.json')==read(O/'matching.json')['inputs']
    expected={h:subset(stage,h) for h in 'RN'}
    assert [j for j,x in expected['R']]==[j for j,x in expected['N']]
    for s in stage_seeds(stage):
        for cond in orders(s):
            a,h=cond;eps=expected[h];folder=D/stage/str(s)/cond
            files=sorted(folder.glob('*.json'))
            assert len(files)==math.ceil(len(eps)/BS)
            for n,p in enumerate(files):
                b=read(p);rows=b['rows']
                assert p.name==f'{n:04}.json' and b['config']==config and b['run']==RUN and b['stage']==stage
                assert b['device']==cards[s%2]['uuid'] and b['weight']==weights[s,a]
                assert b['seed']==s and b['arm']+b['mode']==cond and b['batch']==n
                batch=eps[n*BS:n*BS+BS]
                assert b['width']==max(len(x['ids']) for j,x in batch) and b['width']+96<=2048
                assert b['generated']==sum(len(z['ids']) for z in rows)
                for r,(j,x) in zip(rows,batch,strict=True):
                    assert (r['index'],r['i'],r['cell'],r['sig'],r['screen'])==(j,j,h,sha(dump(x)),x['sha'])
                    assert r['callbacks']==0 and r['hash']==sha(dump([r['ids'],r['text']]))
                    assert 0<len(r['ids'])<=96 and not ENDS.intersection(r['ids'][:-1])
                    assert r['eos']==(r['ids'][-1] in ENDS) and r['cap']==(not r['eos']) and (r['eos'] or len(r['ids'])==96)
                yield p,b

def validate(stage,config):
    out={};count=0;seconds=0.;peak=0
    for p,b in batches(stage,config):
        out[str(p.relative_to(D))]=digest(p)
        count+=len(b['rows']);seconds+=b['generate_s'];peak=max(peak,b['allocated'])
    assert count==4*len(stage_seeds(stage))*len(subset(stage,'R'))
    assert len(list((D/stage).glob('*/*/*.json')))==len(out)
    receipts=[read(p) for p in sorted(D.glob('attempts/'+stage+'-*/receipt.json'))]
    assert receipts and all(r['same_identity'] and r['contexts_restored'] and min(r['util'][-2:])>0 for r in receipts)
    put(D/(stage+'.seal'),out)
    put(O/(stage+'.json'),dict(run=RUN,config=config,stage=stage,count=count,batches=len(out),seal=digest(D/(stage+'.seal')),generate_s=seconds,peak_bytes=peak,receipts=receipts))
    log('sealed',stage,count,'replies',count/seconds,'replies per generation second')
def flow():
    assert RUN
    lk=lock(P/'flow.lock')
    assert not (O/'production.json').exists()
    config=freeze()
    log('frozen protocol and engine',config)
    cards=read(D/'assignment.json')
    (D/'attempts').mkdir(exist_ok=True)
    for stage in ['smoke','production']:
        if (O/(stage+'.json')).exists():
            assert read(O/(stage+'.json'))['seal']==digest(D/(stage+'.seal'))
            continue
        if stage=='production' and not (O/'production_settings.json').exists():
            put(O/'production_settings.json',dict(time=stamp(),config=config,smoke=digest(O/'smoke.json'),batch=BS,order={s:orders(s) for s in SEEDS},devices={s:cards[s%2]['uuid'] for s in SEEDS}))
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
if __name__=='__main__':
    if sys.argv[1:]==['freeze']:log('frozen',freeze())
    else:
        with (D/('util-'+uuid.uuid4().hex+'.csv')).open('x') as fh:
            u=','.join(c['uuid'] for c in read(D/'assignment.json'))
            monitor=subprocess.Popen(['nvidia-smi','-i',u,'--query-gpu=timestamp,index,utilization.gpu,memory.used','--format=csv,noheader,nounits','-l','1'],stdout=fh)
            try:
                time.sleep(1.2);assert monitor.poll() is None
                flow()
                assert monitor.poll() is None
            finally:
                monitor.terminate();monitor.wait(timeout=10)
