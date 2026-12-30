"""Finalize the private file ledger and public aggregate checksums, once verification passes."""
from core import *
import importlib.metadata as md
def main():
    assert RUN and read(D/'manifest.json')['stage']=='sealed'
    assert read(O/'coverage.json')['rows']==64000
    logs=sorted(D.glob('post-*.log'))
    verified=[p for p in logs if 'PASS private permissions' in p.read_text() and 'graphics complete' in p.read_text()]
    assert verified
    assert (D/'stats_tests.log').read_text().splitlines()[-1].split()[1]=='PASS'
    copies=['audit.log','tests.log','stats_tests.log','provenance.log',verified[0].name]
    text='\n'.join((D/f).read_text() for f in copies)
    assert str(A) not in text
    put(O/'verification.log',text)
    files={}
    for stage in ['smoke','pilot','production']:
        seal=read(D/(stage+'.seal'))
        assert len(seal)==read(O/(stage+'.json'))['batches']
        files.update(seal)
    for f in sorted(D.rglob('*')):
        if not f.is_file() or f.name=='ledger.json':continue
        key=str(f.relative_to(D))
        if key not in files:files[key]=digest(f)
    put(D/'ledger.json',files)
    index={k:h for k,h in files.items() if '/' not in k or k.startswith('attempts/')}
    put(O/'private_index.json',dict(run=RUN,private_parent='../.bhe_q400',ledger_sha256=digest(D/'ledger.json'),files=len(files),
        stage_batches={s:len(read(D/(s+'.seal'))) for s in ['smoke','pilot','production']},files_excluding_batches=index,
        initial_changes=digest(P/'initial.status'),replay=digest(P/'replay.log')))
    put(O/'analysis_environment.json',dict(python=sys.version,packages={p:md.version(p) for p in ['numpy','scipy','statsmodels','pandas','matplotlib','pillow','pymupdf']}))
    allfiles=sorted([p for p in B.iterdir() if p.is_file()]+[p for p in O.iterdir() if p.is_file() and p.name!='SHA256SUMS'])
    put(O/'SHA256SUMS',''.join(f'{digest(p)}  {p.relative_to(B)}\n' for p in allfiles))
    log('private ledger',len(files),'public checksums',len(allfiles))
if __name__=='__main__':main()
