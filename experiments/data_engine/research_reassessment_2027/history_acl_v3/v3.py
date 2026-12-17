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
SESSION='ac-acl-v3-flow'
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
