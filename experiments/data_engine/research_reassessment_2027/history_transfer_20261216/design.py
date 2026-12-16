"""Common definitions. No gold files or future screens in the model inputs."""
from pathlib import Path
import sys,os,time,subprocess,collections
N=Path(__file__).resolve().parent
J=N/'private'
H=N.parent/'history_resume_20261215'
D0=N.parent/'history_dsw34193_20261215'
sys.path.insert(0,str(H))
from protocol import *
from experiment import CP,PY
REV9='c202236235762e1c871ad0ccb60c8ee5ba337b9a'
BASE9=J/'model'/REV9
PY9=J/'env/bin/python'
ARMS=('D','U2','R2','H','T','HR','TR')
NATIVE=T.SYSTEM.replace('coordinates normalized from 0 to 1','integer coordinates from 0 to 1000 relative to the image width and height, origin at top left')
assert NATIVE!=T.SYSTEM
def log(*args):print(time.strftime('%FT%TZ',time.gmtime()),*args,flush=True)
def arm_text(goal,hist,a):
    if a in ('D','R2','U2','S2'):return prompt(goal,a)
    assert a in ARMS and 1<=len(hist)<=3
    logrows=[dict(action=z['action']) for z in hist] if a.startswith('T') else list(hist)
    if a.endswith('R'):logrows.reverse()
    return prompt(goal,'I2',logrows)
def requests(c):
    assert c in ('A','B','dev')
    cases=get(J/f'{c}.cases')
    req=[]
    for i,x in enumerate(cases):
        for a in (ARMS if c!='dev' else ('U2',x['policy'])):
            text=arm_text(x['goal'],x['history'],a)
            req.append(dict(id=key(0,a,x['source_id']),text=text,sha=x['sha'],path=x['path']))
    assert len({z['id'] for z in req})==len(req)==(240 if c=='dev' else 7000)
    return req
def spec(ph):
    assert ph in ('A','dev','B3','B9')
    nine=ph in ('dev','B9')
    env=dict(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',
             TOKENIZERS_PARALLELISM='false',PYTHONNOUSERSITE='1')
    if not nine:env['PYTHONPATH']=str(ROOT/'experiments/gui_factory/learning-20261117-v2/deps')
    else:env['PYTHONPATH']=''
    policies=(0,) if ph=='dev' else (0,1,2) if ph=='B9' else SEEDS
    return dict(allowed_gpu_indices=list(range(4)),max_parallel=min(3,len(policies)),sample_seconds=4,
        lease_timeout_seconds=96000,jobs=[dict(name=f'transfer_{ph}_{s}',cwd=str(ROOT),
        memory_gib=40,timeout_seconds=28000,env=env,argv=[str(PY9 if nine else PY),'-Bu',str(N/'worker.py'),ph,str(s)]) for s in policies])
def check_old():
    for name,d in [('FREEZE.sha256',H),('manager.sha256',ROOT),('node.sha256',ROOT),('registration.sha256',ROOT)]:
        f=(H if name in ('FREEZE.sha256','manager.sha256') else D0)/name
        subprocess.run(['sha256sum','--quiet','-c',str(f)],cwd=d,check=True)
def materialize():
    check_old()
    for k,d in get(H/'cohort_inputs.json').items():
        if 'gui_odyssey' not in k:record(ROOT/k,d)
    inv=get(H/'audit_inputs.json')
    for s in SEEDS:
        for a in ('adapter_config.json','adapter_model.safetensors'):
            f=CP(s)/a
            record(f,inv[str(f.relative_to(ROOT))])
    for k,d in get(OLD/'base_hashes.json').items():record(ROOT/k,d)
    for c in ('A','B','dev'):
        v=requests(c)
        save(J/f'{c}.req',v)
        log(c,len(v),'requests',digest(J/f'{c}.req'))
    for ph in ('A','dev','B3','B9'):save(J/f'{ph}.spec',spec(ph))
    save(N/'design.json',dict(system=T.SYSTEM,native_dev=NATIVE,arms=ARMS,decode=DECODE,pixels=PIXELS,seeds=SEEDS,pin=REV9,
        templates={a:arm_text('EXAMPLE',[dict(action='click',x=0.1,y=0.3),dict(action='back')],a) for a in ARMS}))
if __name__=='__main__':materialize()
