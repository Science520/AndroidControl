"""Build a temporary typesetting fixture and check the actual draft independently."""
from pathlib import Path
import tempfile,shutil,subprocess,ast
import publish as pub
import json,hashlib
p=pub.P
for f in p.parent.glob('*.py'): ast.parse(f.read_text())
for k,v in pub.read(pub.W/'manifest.json')['hashes'].items():assert hashlib.sha256((pub.W/k).read_bytes()).hexdigest()==v,k
print('frozen inputs verified')
pub.build()
with tempfile.TemporaryDirectory(dir=pub.W/'private') as root:
    d=Path(root)
    for f in p.iterdir():
        if f.suffix in ('.bib','.bst','.tex','.sty','.pdf','.sh') and f.name!='main.pdf':shutil.copy(f,d/f.name)
    (d/'build.sh').write_text((d/'build.sh').read_text().replace('../../history_acl_v5',str(pub.W.parent/'history_acl_v5')))
    tests=[dict(suite=s,contrast=c,outcome=k,pp=-11.11,lo=-22.22,hi=-2.22,holm=0) for s,c in [('event','T'),('replica','K')]+[('transfer','T_'+a+'_'+b+'_complete') for a in ['event','prose'] for b in ['match','mismatch']] for k in ['M','wrong']]
    (d/'results.tex').write_text(pub.results(tests,dict(beneficial={},event_gate=dict(event=False,transfer=False))))
    pub.P=d
    pub.build()
print('temporary fixture validated')
