"""Common read-only inputs and atomic run-local storage."""
import os, json, hashlib, sys, time, uuid, fcntl, datetime
from pathlib import Path
if not __debug__: raise RuntimeError('Assertions required')
os.umask(0o077)
B=Path(__file__).resolve().parent
V=B.parent/'history_acl_v9'
A=B.parents[3]
Q=V/'private'
P=A.parent/'.bhe_q400'
RUN=os.getenv('BHE_RUN','')
assert not RUN or (RUN.isascii() and RUN.replace('-','').isalnum())
D=P/RUN
O=B/'results'/RUN
sys.path.insert(0,str(V))
SEEDS=range(5116,5124)
CEL=('Q3','Q4','Q5','Q6','Q7')
FAM={'T':CEL[:3],'X':CEL[3:]}
SALT='BHE-Q400-20261230|'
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
def subset(stage):
    episodes=(V/'Q2_episodes.sha256').read_text().splitlines()
    ix=sorted(range(400),key=lambda i:sha(SALT+episodes[i]))[:dict(smoke=32,pilot=100,production=400)[stage]]
    cells=CEL if stage=='production' else ('Q4','Q7')
    return [(j,x) for j,x in enumerate(read(Q/'b.eval')) if x['folder']=='Q2' and x['cell'] in cells and x['i'] in ix]
def orders(s):
    i=s-5116
    arms='SZ' if (i%2)^(i//4)==0 else 'ZS'
    modes='FG' if ((i//2)%2)^(i//4)==0 else 'GF'
    return [a+m for a in arms for m in modes]
def stage_seeds(stage):return list(SEEDS)[:dict(smoke=1,pilot=2,production=8)[stage]]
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
