from pathlib import Path
import sys
w=Path(__file__).resolve().parent
v=w.parent/'history_acl_v3'
sys.path.insert(0,str(v))
import inventory as a
def compare(p,data,*args):
    if p.name=='exposure.json':assert data==a.read(p)
    elif p.name=='O.cases':
        assert data[:300]==a.read(p)
        a.put(w/'private/N.cases',data[300:],True)
    elif p.name=='O.gold':
        assert data.items()>=a.read(p).items()
        a.put(w/'private/N.gold',{k:z for k,z in data.items() if k not in a.read(p)},True)
    elif p.name=='odyssey.json':a.put(w/'inventory.json',data,True)
    else: assert p.name=='inventory_inputs.json'
code=(v/'inventory.py').read_text().replace("if len(records)>=300:st['after_cap']+=1;continue","if len(records)>=300:st['after_first_300']+=1").replace('==300 and all','>=300 and all')
ns=dict(__file__=str(v/'inventory.py'),__name__='inventory4')
exec(compile(code,'extended','exec'),ns)
ns['put']=compare
ns['access']()
ns['audit']()
