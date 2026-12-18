from pathlib import Path
import sys,json
v=Path(__file__).resolve().parent.parent/'history_acl_v3'
sys.path.insert(0,str(v))
import rescore as r
def compare(p,data,*args):
    assert p.exists() and json.loads(p.read_bytes())==json.loads(json.dumps(data)),p.name
r.put=compare
for c in 'EO G'.replace(' ',''): r.replay(c,v/'private'/f'{c}-1')
