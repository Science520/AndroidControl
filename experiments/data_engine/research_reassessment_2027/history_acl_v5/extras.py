from tests5 import model
from cycle import *
def custom(i,arm,fn,grammar=False):
    arg=plan(i,5101,arm,0,str(Q/fn),'s',model(5101,arm))
    if grammar:arg.update(worker='constrained.py')
    return arg
def two(name,fn,timeout,extra,grammar=False):
    return run(name,[custom(i,arm,fn,grammar) for i,arm in enumerate(['fixed','all_four'])],timeout,extra)
def runextras(n):
    assert n in [128,562] and (Q/'s.completed').exists()
    put(Q/'grammar',dump([r for r in read(B4/'Nb') if r['i']<128 and r['cell'] in ['Haab','Taab']]),True)
    keys=['E1','L2','E2','L3','E3','L4','E4','P']
    files=[W/a for a in ['EXTRA.md','conditions.py','extras.py','grammar.py','constrained.py','wording.csv','EVAL_LOCK_s.json']]+[Q/f for f in ['controls','noveldev','novel','empty','grammar']]+[Q/('w'+k) for k in keys]
    f=seal('EXTRA_LOCK',files,n=n)
    put(Q/'wdev',dump(read(Q/'noveldev')+read(Q/'empty')),True)
    d=two('exdev','wdev',1600,[f])
    subprocess.run([PY,'-Bu',W/'supp.py','dev'],env=cpu_env(False),check=True)
    both=read(W/'event_gate.json')['both']
    put(Q/'additional',dump(read(Q/'controls')+(read(Q/'novel') if both else [])),True)
    two('excontrol','additional',3400,[f])
    two('exgrammar','grammar',1650,[f,W/'grammar.py'],True)
    for j,parts in enumerate([keys[:4],keys[4:]]):
        items=[]
        for code in parts:items.extend(read(Q/('w'+code))[:10*n])
        put(Q/f'words{j}',dump(items),True)
        two(f'exword{j}',f'words{j}',14000 if n==562 else 4600,[f])
if __name__=='__main__':runextras(int(sys.argv[1]))
