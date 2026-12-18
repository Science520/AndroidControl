from pathlib import Path
import tempfile,zipfile,hashlib,os,subprocess,sys,shutil,re,json
import fitz,csv,io
w=Path(__file__).resolve().parent
q=w/'private'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def run():
    inputs=[p for p in w.glob('*.csv') if not p.name.startswith(('matched_','counts414','PRIOR_ART','coverage','fit_proof')) and not p.stem.endswith('strata')]
    inputs += [w/x for x in ('VERIFY.md','verify_public.py','publish4.py','figures4.py','estimates.py','second.json','verdict.json','donor.json')]
    inputs+=list(w.glob('*.gate.json'))
    inputs+=[x for x in (w/'paper').iterdir() if x.suffix in ('.tex','.sty','.bib','.bst','.pdf','.sh')]
    inputs=sorted(set(inputs))
    for f in inputs:
        assert f.is_file() and not f.is_symlink()
        if f.suffix=='.pdf':
            doc=fitz.open(f);assert not doc.metadata.get('author')
            data=' '.join(p.get_text() for p in doc)
        else:data=f.read_text()
        assert not re.search('shuhan|audrey|cpfs01|science520|history_acl_v|/home/|@gmail|GPU-[0-9a-f]{8}',data,re.I),f.name
    dest=w/'anonymous.zip'
    # Limit the public ledger to artifacts in this package. Exclude sparse strata and operational evidence.
    members={str(f.relative_to(w)):f.read_bytes() for f in inputs}
    rd=csv.DictReader(io.StringIO(members['LEDGER.csv'].decode()))
    buf=io.StringIO()
    wr=csv.DictWriter(buf,fieldnames=rd.fieldnames)
    wr.writeheader()
    for row in rd:
        if row['artifact'] in members:
            assert row['artifact_hash']==hashlib.sha256(members[row['artifact']]).hexdigest()
            wr.writerow(row)
    members['LEDGER.csv']=buf.getvalue().encode()
    with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for path,data in members.items():z.writestr(path,data)
        z.writestr('SHA256SUMS',''.join(hashlib.sha256(data).hexdigest()+'  '+path+'\n' for path,data in members.items()))
    root=Path(tempfile.mkdtemp(dir=q,prefix='clean_'))
    with zipfile.ZipFile(dest) as z:z.extractall(root)
    subprocess.run(['sha256sum','-c','--quiet','SHA256SUMS'],cwd=root,check=True)
    subprocess.run([sys.executable,'-B','verify_public.py'],cwd=root,check=True)
    before={p.name:sha(p) for p in (root/'paper').glob('*.tex')}
    subprocess.run([sys.executable,'-B','publish4.py'],cwd=root,check=True)
    assert before=={p.name:sha(p) for p in (root/'paper').glob('*.tex')}
    for f in ['archive','effects','transitions','newflow','utility']:
        orig=w/'paper'/(f+'.pdf');new=root/'paper'/orig.name
        assert fitz.open(orig)[0].get_pixmap().samples==fitz.open(new)[0].get_pixmap().samples
    (root/'paper/main.pdf').rename(root/'previous.pdf')
    subprocess.run([q/'tex/tectonic','--only-cached','--keep-logs','--keep-intermediates','main.tex'],cwd=root/'paper',env=dict(os.environ,XDG_CACHE_HOME=str(q/'tex/cache')),check=True)
    subprocess.run([sys.executable,'-B',w/'inspect4.py',root/'paper'],stdout=(w/'paper_check.json').open('w'),check=True)
    doc=fitz.open(root/'paper/main.pdf');old=fitz.open(root/'previous.pdf')
    assert len(doc)==len(old)==9
    for x,y in zip(doc,old):assert x.get_pixmap().samples==y.get_pixmap().samples,x.number
    print('clean rebuild and all page pixels match',len(doc),len(inputs),sha(dest))
    (w/'package_check.json').write_text(json.dumps(dict(members=len(inputs)+1,sha256=sha(dest),page_pixels_equal=True,clean_build=True,verified=True),indent=2)+'\n')
if __name__=='__main__':run()
