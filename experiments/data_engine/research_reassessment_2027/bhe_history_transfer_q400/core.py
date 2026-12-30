"""Common read-only inputs and atomic run-local storage."""
import os, json, hashlib, sys, time, uuid, fcntl, datetime
from pathlib import Path
if not __debug__: raise RuntimeError('Assertions required')
os.umask(0o077)
B=Path(__file__).resolve().parent
V=B.parent/'history_acl_v9'
A=B.parents[3]
Q=V/'private'
P=A.parent/'.bhe_transfer'
RUN=os.getenv('BHE_RUN','')
assert not RUN or (RUN.isascii() and RUN.replace('-','').isalnum())
D=P/RUN
O=B/'results'/RUN
sys.path.insert(0,str(V))
SEEDS=range(5116,5124)
REV='66285546d2b821cf421d4f5eb2576359d3770cd3'
BASE=A/'experiments/remote_a100/runtime/models/qwen25_vl_3b'/REV
ENDS={151645,151643}
def stamp():return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
def log(*args):print(stamp(),*args,flush=True)
def read(p):return json.loads(Path(p).read_bytes())
def dump(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def digest(f):
    with open(f,'rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def put(f,x,mutable=False):
    f=Path(f)
    s=x if isinstance(x,str) else json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n'
    if f.exists() and not mutable:
        assert f.read_text()==s,f
        return
    t=f.with_name('.'+f.name+uuid.uuid4().hex)
    with t.open('x') as h:h.write(s);h.flush();os.fsync(h.fileno())
    if mutable:os.replace(t,f)
    else:t.chmod(0o400);os.link(t,f);t.unlink()
def lock(p):
    f=p.open('a')
    fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    return f
def adapter(s,a):
    assert s in SEEDS and a in 'SZ'
    b=f'bc{(8 if a=="S" else 6)+(s-5116)//4:02}'
    return Q/(b+'-1')/f'acl9_{b}_1_{(s-5116)%4}'/'3000'
def subset(stage,mode=None):
    assert stage in ('smoke','production')
    inputs=read(D/'inputs.json')
    ids=sorted(map(int,inputs),key=lambda i:sha('history-transfer-v1|'+str(i)))
    if stage=='smoke':ids=ids[:8]
    return [(i,inputs[str(i)][h]) for i in ids for h in (mode or 'RN')]
def orders(s):
    j=s-5116
    return [a+h for a in ('SZ' if j%2==0 else 'ZS') for h in ('RN' if (j//2)%2==0 else 'NR')]
def stage_seeds(stage):return list(SEEDS)[:dict(smoke=1,production=8)[stage]]
def checked_score(text,o,y,cap):
    from score9 import measure,KEYS
    from independent9 import assess
    from corrections9 import score
    z=measure(text,o,y,cap)
    assert all(z[k]==v for k,v in assess(text,o,y,not cap).items() if k!='click')
    orig,f,missing,extra=score(text,KEYS[o],y,not cap)
    assert (orig,missing,extra)==(z['Y'],z['M'],z['extra'])
    z.update(filtered=f,valid=1-z['I'],truncated=int(cap),forbidden=extra)
    return z
