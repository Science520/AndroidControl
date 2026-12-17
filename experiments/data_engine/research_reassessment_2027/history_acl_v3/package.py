"""Local evidence ZIP from an allowlist. No network, leases, identities or per-instance predictions."""
from pathlib import Path
import hashlib,zipfile,io,subprocess,sys,csv,json,re
D=Path(__file__).resolve().parent
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def package(preview=False):
    if not preview:assert json.loads((D/'final.json').read_text())['complete']
    if not preview:assert json.loads((D/'private/status.json').read_text())['state']=='DONE'
    files=['design_record.json','verdict.json','cost.json','paper_check.json','precision.json','odyssey.json','exposure.json','C_replay.json','P1_review.json','P2_review.json','M_review.json','verify_aggregates.py','quantiles.py','figures.py','paper_tables.py','LEDGER.csv','final.json']
    files+=[p.name for p in D.glob('*.csv') if p.name not in ('PRIOR_ART.csv','new_search.csv','LEDGER.csv')]
    files+=['paper/'+name for name in ('main.tex','main.pdf','references.bib','acl.sty','acl_natbib.bst','intervention.pdf','benefits.pdf','flows.pdf','benefits.png','flows.png','intervention.png','draft.md','build.sh')]+[str(x.relative_to(D)) for x in (D/'paper').glob('*.tex') if x.name!='main.tex']
    files+=['README_EVIDENCE.md']
    if preview:files.remove('final.json')
    files=sorted(set(files))
    for f in files:
        assert not f.startswith('private') and not (D/f).is_symlink()
        if f.endswith(('.tex','.md','.json','.csv','.bib','.py')):
            data=(D/f).read_text()
            assert not re.search(r'/home/|/cpfs|@gmail|GPU-[a-f0-9]{7}|dsw[0-9]|Science520|shuhan|ac:\d+:\d+|go:\d+:\d+',data,re.I),f
    hashes={p.name:digest(p) for p in D.iterdir() if p.is_file() and p.suffix in ('.json','.csv')}
    for r in csv.DictReader((D/'LEDGER.csv').open()):
        assert r['sha256']==hashes[r['artifact']]
    heads=''.join(digest(D/f)+'  '+f+'\n' for f in files)
    z=D/'evidence.zip'
    with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED) as arc:
        for f in files:
            if f=='LEDGER.csv':
                out=io.StringIO();writer=csv.writer(out,lineterminator='\n')
                rr=list(csv.reader((D/f).open()))
                writer.writerows([rr[0]]+[r for r in rr[1:] if r[1] in files])
                data=out.getvalue().encode()
                heads=heads.replace(digest(D/f)+'  '+f,hashlib.sha256(data).hexdigest()+'  '+f)
            else:data=(D/f).read_bytes()
            arc.writestr(f,data)
        arc.writestr('SHA256SUMS',heads)
    with zipfile.ZipFile(z) as arc:
        assert arc.testzip() is None
        for line in arc.read('SHA256SUMS').decode().splitlines():
            h,key=line.split('  ',1)
            assert hashlib.sha256(arc.read(key)).hexdigest()==h
    print(z.name,z.stat().st_size,digest(z),len(files))
def seal():
    f=D/'FINAL.sha256'
    scope=[p for p in D.iterdir() if p.is_file() and p!=f]+[p for p in (D/'paper').iterdir() if p.suffix in ('.tex','.bib','.sh','.pdf','.sty','.bst','.md','.png')]
    f.write_text(''.join(digest(p)+'  '+str(p.relative_to(D))+'\n' for p in sorted(scope)))
    subprocess.run(['sha256sum','--quiet','-c',f.name],cwd=D,check=True)
if __name__=='__main__':
    if '--preview' in sys.argv:package(True)
    else:package();seal()
