"""Portable offline interfaces. Set CONTROL_PRIVATE to an empty restricted run root."""
import os,sys,json,datetime,hashlib,time,uuid
from pathlib import Path
from templates import MODES
if not __debug__:raise RuntimeError('Enable assertions')
os.umask(0o077)
B=Path(__file__).resolve().parent
V=B.parent/'history_acl_v9'
A=B.parents[3]
Q=V/'private'
D=Path(os.environ['CONTROL_PRIVATE']).resolve()
RUN=D.name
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
def adapter(s,a):
    assert s in SEEDS and a in 'SZ'
    b=f'bc{(8 if a=="S" else 6)+(s-5116)//4:02}'
    return Q/(b+'-1')/f'acl9_{b}_1_{(s-5116)%4}'/'3000'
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
def orders(s):
    j=s-5116
    hs=MODES[j%7:]+MODES[:j%7]
    if (j//2)%2:hs=hs[::-1]
    return [(a,h) for a in ('SZ' if j%2==0 else 'ZS') for h in hs]
def batches(schedule,stage,h):
    return [b for b in schedule if h in b['modes'] and (stage=='production' or b['smoke'])]
