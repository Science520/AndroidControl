"""Portable offline interfaces. Set CONTROL_PRIVATE to an empty restricted run root."""
import os,sys,json,datetime,hashlib,time,uuid
from pathlib import Path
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
F=V.parent/'history_acl_v5/private'
MODELS=dict(q=BASE,g=Q/'net/glm',e=Q/'net/gemma',t=F/'net/tars')
def seeds(m):return list(SEEDS)[:8 if m=='q' else 6]
def rows(p):
    with open(p) as fr:
        for line in fr:yield json.loads(line)
def setup(m):
    if m=='e':sys.path.insert(0,str(Q/'gemma_deps'))
    if m in 'ge':sys.path.insert(0,str(F/'peft9'))
