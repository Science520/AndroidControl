"""Frozen protocol and input-only definitions for the format experiment."""
from pathlib import Path
import sys
F=Path(__file__).resolve().parent
ARCH=F.parent/'history_transfer_20261216'
sys.path.append(str(ARCH))
from design import *
from design import spec as oldspec
import uuid,fcntl,datetime
P=F/'private'
SITE=D0/'private/site'
MAN=SITE/'experiments/gui_factory/resource_manager/v5_selective/selective.py'
PRE=SITE/OLD.relative_to(ROOT)/'preflight.py'
REVIEW=ROOT/'experiments/remote_a100/runtime/review-env/bin/python'
C_ARMS=('D','H','T','H_event','T_event','H_kind','T_kind')
DEV=('dev1','dev2','dev3')
PHASES=('C3',*DEV,'V','B3','B9','C9')
EXPLICIT=' Return exactly one JSON object with no surrounding text. For click and long_press, use two separate keys "x" and "y", each a single numeric scalar from 0 to 1 inclusive. Never use a list or pixel coordinates. Include every field required for the selected action.'
EXAMPLES='\nSynthetic examples of valid outputs (choose only one action for the actual task):\n'+'\n'.join(T.dumps(v) for v in [dict(action='click',x=0.32,y=0.71),dict(action='long_press',x=0.62,y=0.41),dict(action='scroll',direction='down'),dict(action='type',text='sample'),dict(action='open_app',app_name='Example App'),dict(action='back'),dict(action='home'),dict(action='wait')])
SYSTEMS=[T.SYSTEM,T.SYSTEM+EXPLICIT,T.SYSTEM+EXPLICIT+EXAMPLES]
STOP9={248046,248044}
SESSION='ac-history-v2-flow'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p):return json.loads(p.read_bytes())
def put(p,v,once=False):
    text=v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n'
    if once and p.exists():
        assert p.read_text()==text,p.name
        return
    t=p.with_name('.'+p.name+'.'+uuid.uuid4().hex)
    with t.open('x') as f:
        f.write(text);f.flush();os.fsync(f.fileno())
    if once:
        t.chmod(0o400);os.link(t,p);t.unlink()
    else:os.replace(t,p)
def lock(p):
    f=p.open('a')
    fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    return f
def ctext(x,a):
    assert a in C_ARMS
    base,_,alias=a.partition('_')
    text=arm_text(x['goal'],x['history'],base)
    if not alias:return text
    h=x['history'] if base=='H' else [dict(action=v['action']) for v in x['history']]
    assert all(T.valid(v) or (set(v)=={'action','x','y'} and v['action']=='click' and v['x']>1 and 0<=v['y']<=1) for v in x['history'])
    renamed=[]
    for v in h:
        assert alias not in v and 'action' in v
        z={alias if k=='action' else k:r for k,r in v.items()}
        assert T.dumps(z)==T.dumps(v).replace('"action":',f'"{alias}":',1)
        assert T.dumps({'action' if k==alias else k:r for k,r in z.items()})==T.dumps(v)
        renamed.append(z)
    assert text==prompt(x['goal'],'I2',h)
    return prompt(x['goal'],'I2',renamed)
def cohort(ph):return 'dev' if ph in DEV else ph[0]
def arms(c,x):return C_ARMS if c=='C' else ARMS if c=='B' else ('U2',x['policy'])
def make(c):
    out=[]
    for i,x in enumerate(read(P/f'{c}.cases')):
        for a in arms(c,x):
            text=ctext(x,a) if c=='C' else arm_text(x['goal'],x['history'],a)
            out.append(dict(id=key(0,a,x['source_id']),arm=a,index=i,sha=x['sha'],path=x['path'],text=text))
    assert len(out)==len({z['id'] for z in out})==dict(dev=240,V=800,B=7000,C=7000)[c]
    if c in ('B','dev'):
        assert [{k:v for k,v in z.items() if k not in ('arm','index')} for z in out]==get(J/f'{c}.req')
    return out
def nine(ph):return ph not in ('B3','C3')
def system(ph):
    if not nine(ph):return T.SYSTEM
    ch=ph if ph in DEV else read(F/'winner.json')['phase']
    return SYSTEMS[DEV.index(ch)]
def groups(ph,s,b):
    if ph in DEV or ph=='V':
        assert s==0
        return [[x] for x in b]
    if nine(ph):
        assert s in range(3)
        return [b[i:i+7] for i in range(7*s,len(b),21)]
    assert s in SEEDS
    return [b[i:i+28] for i in range(0,len(b),28)]
def count(ph):return (247 if ph in DEV else 800 if ph=='V' else 7000 if nine(ph) else 21000)
def jobname(ph,attempt,s):return f'fmt2_{ph}_{attempt}_{s}'
def jobs(ph,attempt):
    assert ph in PHASES and attempt in (1,2)
    template=oldspec('dev' if ph in DEV or ph=='V' else 'B9' if nine(ph) else 'B3')
    for z in template['jobs']:
        s=z['argv'][-1]
        z['name']=jobname(ph,attempt,s)
        z['argv'][2:]=[str(F/'decode.py'),ph,str(attempt),s]
        if not nine(ph):z['env']['PYTORCH_CUDA_ALLOC_CONF']='expandable_segments:True'
        z['timeout_seconds']=3600 if ph in DEV or ph.endswith('3') else 7200
    template['lease_timeout_seconds']=max(z['timeout_seconds'] for z in template['jobs'])+600
    return template
def attempt_dir(ph,k):return P/f'{ph}-{k}'
def proof(ph):
    p=P/f'{ph}.verified'
    v=read(p)
    d=attempt_dir(ph,v['attempt'])
    assert all(digest(d/k)==h for k,h in v['hashes'].items())
    assert read(d/'audit.json')['verified']
    return d
def permit(ph):
    assert ph in PHASES and get(ARCH/'gate_A.json')['pass'] and not get(ARCH/'gate_dev.json')['pass']
    for g in ('gate_A','gate_dev'):assert digest(ARCH/(g+'.json'))==get(ARCH/(g+'_digest.json'))['sha256']
    assert read(P/'control/start.json')['deadline_unix']>time.time()
    if ph in DEV:
        for prev in DEV[:DEV.index(ph)]:
            assert not decision(prev)['pass']
        assert not (F/'winner.json').exists()
    if ph=='V' or ph in ('B3','B9','C9'):
        w=read(F/'winner.json')
        assert decision(w['phase'])['pass'] and w['digest']==digest(F/(w['phase']+'_result.json'))
        assert all(not decision(p)['pass'] for p in DEV[:DEV.index(w['phase'])])
    if ph in ('B3','B9','C9'):
        gate=read(F/'gate_dev_v2.json')
        assert digest(F/'gate_dev_v2.json')==read(F/'gate_dev_v2_digest.json')['sha256']
        assert gate['pass'] and gate['winner']==w and gate['V']==digest(F/'V_result.json') and decision('V')['pass']
    if ph=='B9':proof('B3')
    if ph=='C9':proof('B3');proof('B9')
def decision(ph):
    d=proof(ph);r=read(F/f'{ph}_result.json')
    assert r['proof']==digest(P/f'{ph}.verified') and r['replay']==digest(d/'replay.json')
    assert r['pass']==all(r['checks'].values())
    assert len(r['checks'])==8
    return r
def cut_tokens(ids,ends,pad):
    assert 0<len(ids)<=96
    stop=next((i+1 for i,t in enumerate(ids) if t in ends),len(ids))
    assert all(t==pad for t in ids[stop:])
    assert ids[stop-1] in ends or stop==96
    return ids[:stop]
def decode(tok,ids,ends,is9):
    assert cut_tokens(ids,ends,tok.pad_token_id)==ids
    return tok.decode(ids[:-1] if is9 and ids[-1] in ends else ids,skip_special_tokens=not is9)
def maskenv(is9):
    e=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONNOUSERSITE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false',PYTHONDONTWRITEBYTECODE='1')
    if is9:e['LD_PRELOAD']=sys.base_prefix+'/lib/libstdc++.so.6'
    return e
def cpu_env(is9):
    return dict(maskenv(is9),CUDA_VISIBLE_DEVICES='',PYTHONPATH='' if is9 else str(ROOT/'experiments/gui_factory/learning-20261117-v2/deps'))
def evidence():
    check_old()
    assert read(ARCH/'gate_A.json')['pass'] and not read(ARCH/'gate_dev.json')['pass']
    assert all(not (J/z).exists() for z in ['B3','B9'])
    for c in ['C','dev','V','B']:put(P/f'{c}.req',make(c),True)
    for ph in PHASES:
        for k in (1,2):put(P/f'{ph}-{k}.spec',jobs(ph,k),True)
    put(F/'protocol.json',dict(arms_C=C_ARMS,arms_B=ARMS,systems=SYSTEMS,seeds=SEEDS,decode=DECODE,stops=sorted(STOP9),example={a:ctext(dict(goal='Example',history=[dict(action='click',x=0.1,y=0.2)]),a) for a in C_ARMS}),True)
    log('PASS distinct manifests and archive parity')
if __name__=='__main__':evidence()
