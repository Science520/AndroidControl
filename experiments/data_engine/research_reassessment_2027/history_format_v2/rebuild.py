"""Run the archived selection in a new directory, extending only the extraction ranges."""
from pathlib import Path
import sys
F=Path(__file__).resolve().parent
ARCH=F.parent/'history_transfer_20261216'
src=(ARCH/'pool.py').read_text()
def change(a,b):
    global src
    assert src.count(a)==1
    src=src.replace(a,b)
change("for label,beg in [('A',1060),('B',2060)]:","for label,beg in [('A',1060),('B',2060),('C',3060),('V',4060)]:\n        size=200 if label=='V' else 1000")
change('beg:beg+1000','beg:beg+size')
change('assert len(records)==len(refs)==1000',"""    if label=='V':
                records[-1]['policy']='R2'
                first=seq[0]
                pic=first['screenshot']
                refs[a]=cv(first)
                records.insert(len(records)-1,dict(source_id=a,goal=first['instruction'],history=[],path=pic['path'],sha=pic['sha256'],policy='S2'))
        assert len(records)==len(refs)==(400 if label=='V' else 1000)""")
change('end=beg+1000,episodes=len(records)','end=beg+size,episodes=size')
exec(compile(src,str(ARCH/'pool.py'),'exec'),dict(__name__='__main__',__file__=__file__))
import hashlib
for f in ['ordered.json']+[a+'.'+b for a in ('dev','A','B') for b in ('cases','gold')]:
    assert (F/'private'/f).read_bytes()==(ARCH/'private'/f).read_bytes()
print('PASS identical ordered pool, A, B, dev, C/V exact screen exclusions')
