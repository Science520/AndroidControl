"""Build immutable local payloads. Only v5 may run a worker after approval."""
import os
import sys
import time
import ast
from collections import defaultdict
from protocol import *

PRIVATE=HERE/'private'
PHASES=('pilot','detail','full','confirm')
V5=ROOT/'experiments/gui_factory/resource_manager/v5_selective'
PY=ROOT/'experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python'
CP=lambda seed:A/f'runs/goal_history_seed{seed}/checkpoint-02000'
OUT=HERE/'outputs'

class Log:
    """The task flag persists when the action buffer is lost."""
    def __init__(self):
        self.flag=None
        self.buffer=[]
    def start(self):
        self.flag=False
        self.buffer.clear()
    def committed(self,action):
        self.flag=True
        self.buffer.append(action)
        self.buffer=self.buffer[-3:]
    def truncate(self):
        self.buffer.clear()

def cases(phase):
    if phase in ('pilot','detail','full'):
        v=A/'data/eval_validation.jsonl'
        record(v,get(OLD/'history_inputs.json')[str(v.relative_to(ROOT))])
        result=[]
        log=defaultdict(list)
        for x in sorted(rows(v),key=lambda r:(r['episode_id'],r['step_id'])):
            prev=log[x['episode_id']]
            assert x['step_id']==len(prev) and x['history']==prev[-3:]
            if prev:
                if phase=='full': x['history']=prev.copy()
                result.append(x)
            prev.append(x['target'])
        assert len(result)==553 and all(x['history'] for x in result)
        return result
    assert phase in ('dev','confirm')
    f=PRIVATE/'cohort.json'
    record(f,get(HERE/'replication_inventory.json')['androidcontrol']['cohort_sha256'])
    ids=get(f)
    selected={i for pair in ids[phase] for i in pair}
    eps={i.split(':')[1] for i in selected}
    by=defaultdict(list)
    source=RR.parent/'v2/A/records.jsonl'
    record(source,get(A/'data/manifest.json')['source_records_sha256'])
    for x in rows(source):
        if x['episode_id'] in eps:
            assert x['split']=='train'
            by[x['episode_id']].append(x)
    # Same pure action converter as the archived trainer, never execute its data builder.
    p=A/'build_data.py'
    record(p,get(HERE/'audit_inputs.json')[str(p.relative_to(ROOT))])
    node=next(z for z in ast.parse(p.read_text()).body if isinstance(z,ast.FunctionDef) and z.name=='target')
    ns={}
    exec(compile(ast.Module([node],[]),str(p),'exec'),ns)
    convert=ns['target']
    result=[]
    for e in sorted(eps):
        log=Log()
        log.start()
        for step,x in enumerate(sorted(by[e],key=lambda v:v['step_id'])):
            assert x['step_id']==step
            sid=x['source_id']
            if sid in selected:
                im=x['screenshot']
                assert ids['screens'][sid]==im['sha256']
                available=log.buffer.copy()
                log.truncate()
                assert not log.buffer
                # Select the controller response before reading the current reference.
                policy=controller(log.flag)
                result.append(dict(source_id=sid,episode_id=e,step_id=step,goal=x['instruction'],
                              history=available,screenshot=im['path'],screenshot_sha256=im['sha256'],
                              policy=policy,target=convert(x)))
                if log.flag: break
            log.committed(convert(x))
    assert {v['source_id'] for v in result}==selected
    return result

def arms(phase,r):
    if phase=='pilot': return ('U','R')
    if phase=='detail': return ('F',)
    if phase=='full': return ('Full',)
    # S2 or R2 is the equal-length flag policy. Include native N/D rule and original U.
    return ('D','N','U','U2',r['policy'])

def payload(phase,val):
    result=[]
    for r in val:
        for a in arms(phase,r):
            s=prompt(r['goal'],a,r['history'] if a in ('F','Full') else None)
            result.append(dict(id=key(0,a,r['source_id']),text=s,path=r['screenshot'],sha=r['screenshot_sha256']))
    assert len(result)==len(set(x['id'] for x in result))
    return sorted(result,key=lambda x:sha('order-v1|'+x['id']))

def jobs(phase):
    env=dict(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',
             PYTHONPATH=str(ROOT/'experiments/gui_factory/learning-20261117-v2/deps'),TOKENIZERS_PARALLELISM='false')
    timeout=3600 if phase!='confirm' else 24000
    return dict(allowed_gpu_indices=[0,1,2,3],max_parallel=3,sample_seconds=5,lease_timeout_seconds=3*timeout+900,
                jobs=[dict(name=f'{phase}_{s}',cwd=str(ROOT),memory_gib=40,timeout_seconds=timeout,env=env,
                           argv=[str(PY),'-Bu',str(HERE/'experiment.py'),'worker',phase,str(s)]) for s in SEEDS])

def build():
    assert PY.is_file()
    PRIVATE.mkdir(exist_ok=True,mode=0o700)
    save(HERE/'arms.json',dict(values=VALUES,system=T.SYSTEM,decoding=DECODE,pixels=PIXELS,radius=T.RADIUS,
                               seeds=SEEDS,order='sha256(order-v1|id)',example_prompts={
                               a:prompt('EXAMPLE',a,[dict(action='back')] if a in ('F','I2') else None)
                               for a in ('D','N','I2','U','R','F','S2','U2','R2')}))
    for ph in PHASES:
        v=cases(ph)
        payloads=payload(ph,v)
        assert len(payloads)==dict(pilot=1106,detail=553,full=553,confirm=10000)[ph]
        save(PRIVATE/f'{ph}.json',payloads)
        save(PRIVATE/f'{ph}_jobs.json',jobs(ph))
        print(ph,len(v),len(payloads),len(payloads)*3,digest(PRIVATE/f'{ph}.json'))

def verify(phase,base=True):
    inv=get(HERE/'audit_inputs.json')
    for seed in SEEDS:
        for name in ['adapter_config.json','adapter_model.safetensors']:
            f=CP(seed)/name
            record(f,inv[str(f.relative_to(ROOT))])
    if base:
        source=OLD/'base_hashes.json'
        record(source,get(HERE/'processor_inputs.json')[str(source.relative_to(ROOT))])
        for k,h in get(source).items():
            record(ROOT/k,h)
    assert get(PRIVATE/f'{phase}_jobs.json')==jobs(phase)
    for x in get(PRIVATE/f'{phase}.json'):
        record(ROOT/x['path'],x['sha'])
    print('verified',phase,flush=True)

def worker(phase,seed):
    assert phase in PHASES and seed in SEEDS
    lease=Path(os.environ['GUI_GPU_LEASE'])
    assert os.environ['GUI_GPU_LEASE_JOB']==f'{phase}_{seed}'
    assert not os.environ.get('SELECTIVE_FAKE_DIR')
    cfg=get(lease/'lease.json')
    assert cfg['version']==5 and cfg['backend']=='live'
    assert cfg['controller_sha256']==digest(V5/'selective.py')
    assert cfg['spec_sha256']==sha(json.dumps(jobs(phase),sort_keys=True))
    assert os.environ['CUDA_VISIBLE_DEVICES'] in [x['uuid'] for x in cfg['gpus'] if x['allowed']]
    import subprocess
    subprocess.run(['sha256sum','--quiet','-c','FREEZE.sha256'],cwd=HERE,check=True)
    verify(phase,base=False)
    from importlib.metadata import version
    assert all(version(n)==v for n,v in get(HERE/'compatibility.json')['packages'].items())
    import torch
    from transformers import AutoProcessor,Qwen2_5_VLForConditionalGeneration
    from peft import PeftModel
    from PIL import Image
    assert torch.cuda.device_count()==1
    torch.manual_seed(0)  # original cross_eval.py inference RNG, adapters vary by seed
    torch.set_num_threads(2)
    processor=AutoProcessor.from_pretrained(BASE,local_files_only=True,**PIXELS)
    base=Qwen2_5_VLForConditionalGeneration.from_pretrained(BASE,torch_dtype=torch.bfloat16,local_files_only=True,
                                                           attn_implementation='sdpa',device_map={'':'cuda:0'})
    model=PeftModel.from_pretrained(base,CP(seed),is_trainable=False)
    model.eval()
    folder=OUT/phase
    folder.mkdir(exist_ok=True,parents=True)
    with torch.no_grad(),(folder/f'{seed}.jsonl').open('x') as f:
        for j,x in enumerate(get(PRIVATE/f'{phase}.json')):
            messages=[dict(role='system',content=T.SYSTEM),dict(role='user',content=[dict(type='image'),dict(type='text',text=x['text'])])]
            prefix=processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
            image=Image.open(ROOT/x['path']).convert('RGB')
            batch={k:v.to('cuda') for k,v in processor(text=[prefix],images=[image],return_tensors='pt').items()}
            torch.cuda.synchronize()
            tick=time.monotonic()
            ids=model.generate(**batch,**DECODE)
            torch.cuda.synchronize()
            n=batch['input_ids'].shape[1]
            raw=processor.batch_decode(ids[:,n:],skip_special_tokens=True)[0]
            print(dump(dict(id=x['id'],seed=seed,sha=x['sha'],text_hash=sha(x['text']),raw=raw,
                            tokens=int(ids.shape[1]-n),seconds=time.monotonic()-tick,
                            peak_bytes=torch.cuda.max_memory_allocated())),file=f,flush=True)
            if j%50==0: print(j,flush=True)

if __name__=='__main__':
    args=sys.argv[1:]
    if args==['build']: build()
    elif len(args)==2 and args[0]=='verify' and args[1] in PHASES: verify(args[1])
    elif len(args)==3 and args[0]=='worker': worker(args[1],int(args[2]))
    else: raise SystemExit('build | verify pilot|detail|full|confirm')

