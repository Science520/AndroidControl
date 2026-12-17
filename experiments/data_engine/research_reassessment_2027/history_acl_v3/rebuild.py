"""Repeat archived filters and selection exactly. Only extract E, replay the old inventory."""
from pathlib import Path
F=Path(__file__).resolve().parent
ARCH=F.parent/'history_transfer_20261216'
src=(ARCH/'pool.py').read_text()
def change(a,b):
    global src
    assert src.count(a)==1
    src=src.replace(a,b)
change("for label,beg in [('A',1060),('B',2060)]:","""old=n.parent/'history_format_v2/private'
    assert pairs==get(old/'ordered.json')==get(n.parent/'history_transfer_20261216/private/ordered.json')
    for lab,start,count in [('A',1060,1000),('B',2060,1000),('C',3060,1000),('V',4060,200)]:
        prev=get(old/(lab+'.cases'))
        assert [v['source_id'] for v in prev if v['history']]==[b for a,b in pairs[start:start+count]]
        for a,b in pairs[start:start+count]:
            for y in pool[b.split(':')[1]]:
                if y['source_id'] in (a,b):
                    im=y['screenshot']['sha256']
                    assert im not in used
                    used.add(im)
    assert len(used)==8520
    for label,beg in [('E',4260)]:""")
src=src.replace('beg+1000','beg+490').replace('len(refs)==1000','len(refs)==490')
src=src[:src.index("    dev=cases(")]+"""    save(n/'selection.json',dict(stats=stats,cohorts=meta,ordered=digest(j/'ordered.json'),screens=len(used),overlap=0))
    assert len(used)==9500
    od=replicate.odyssey()
    assert od==get(h/'replication_inventory.json')['guiodyssey']
    print(od,flush=True)
run()"""
exec(compile(src,str(ARCH/'pool.py'),'exec'),dict(__name__='__main__',__file__=__file__))
